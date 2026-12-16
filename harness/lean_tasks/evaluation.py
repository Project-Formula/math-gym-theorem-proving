"""Freeze, build, inspect, and use a common Docker environment for the Math Gym benchmark."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from harness.lean_tasks.source import sha, write_json
from harness.lean_tasks.grade import load_task
from harness.lean_tasks.package import ROOT, SUITE
from harness.lean_tasks.public_tools import copy_public


SPEC = ROOT/'eval'
BASE_IMAGE = 'ubuntu@sha256:77eb101c607d6e3d4f5ad0c8a02c2136c689b98aba1f359e6502ba517e5c57ec'
CONTROLLER_FILES = ['harness/lean_tasks/evaluation.py', 'harness/lean_tasks/eval_driver.py']
RUNTIME_FILES = [
    'harness/lean_tasks/source.py',
    'harness/lean_tasks/package.py',
    'harness/lean_tasks/grade.py',
    'harness/lean_tasks/batch.py',
    'harness/lean_tasks/public_tools.py',
    'harness/lean_tasks/eval_worker.py',
    'harness/lean_tasks/eval_cache.py',
    'harness/lean_tasks/Worker.lean',
    'harness/lean_tasks/EvalPublicSession.lean',
    'harness/lean_tasks/PublicSession.lean',
]


def read(path):
    return json.loads(Path(path).read_text())


def file_sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def valid_task_id(value):
    import re
    return bool(re.fullmatch('[a-z0-9-]+/[a-z0-9-]+', value))


def prepare(output: Path, dependency_root: Path, toolchain: Path, *, manifest=None, spec=SPEC, task_root=ROOT):
    output, dependency_root, toolchain = [path.resolve() for path in [output, dependency_root, toolchain]]
    if output.exists():
        raise ValueError('use a new release directory')
    if manifest is None:
        manifest = read(SUITE/'manifest.json')
    protocol = read(spec/'protocol.json')
    if len(manifest['tasks']) != protocol['task_count']:
        raise ValueError('unexpected task count')
    if len({row['id'] for row in manifest['tasks']}) != len(manifest['tasks']):
        raise ValueError('duplicate task ID')
    lock = read(task_root/manifest['tasks'][0]['public']/'lake-manifest.json')
    pins = {package['name']: package['rev'] for package in lock['packages']}
    if pins.get('mathlib') != protocol['environment']['mathlib_revision']:
        raise ValueError('Mathlib differs from protocol')
    dependencies = {}
    for package in lock['packages']:
        name = package['name']
        path = (dependency_root/name).resolve()
        head = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
        if head != package['rev']:
            raise ValueError('dependency revision mismatch: '+name)
        subprocess.run(['git', '-C', str(path), 'diff', '--quiet', 'HEAD'], check=True)
        extra = subprocess.check_output(['git', '-C', str(path), 'ls-files', '--others',
            '--exclude-standard', '--', '*.lean'], text=True)
        if extra.strip():
            raise ValueError('untracked dependency source: '+name)
        dependencies[name] = str(path)
    if file_sha(toolchain/'bin/lean') != protocol['environment']['lean_binary_sha256']:
        raise ValueError('Linux Lean binary differs from the pinned distribution')
    runtime_hashes = {name: file_sha(ROOT/name) for name in RUNTIME_FILES}
    public_hashes = {}
    private_hashes = {}
    task_ids = []
    for row in manifest['tasks']:
        public = task_root/row['public']
        meta, private, fixed = load_task(public, suite=task_root/'tasks')
        if row['id'] != meta['id'] or row['task_sha256'] != file_sha(public/'task.json'):
            raise ValueError('task manifest does not match its frozen packet')
        if not valid_task_id(meta['id']):
            raise ValueError('invalid task id')
        if {p['name']: p['rev'] for p in read(public/'lake-manifest.json')['packages']} != pins:
            raise ValueError('tasks do not share one exact dependency lock')
        task_ids.append(meta['id'])
        public_hashes[meta['id']] = {'task.json': file_sha(public/'task.json'), **meta['files_sha256']}
        private_hashes[meta['id']] = {'Expected.lean': file_sha(private/'Expected.lean'),
                                    'package.json': file_sha(private/'package.json')}
    dataset_sha = sha(json.dumps(public_hashes, sort_keys=True).encode())
    protocol_sha = file_sha(spec/'protocol.json')
    identity = {'protocol_sha256': protocol_sha, 'dataset_sha256': dataset_sha,
                'system_prompt_sha256': file_sha(spec/'system-prompt.txt'),
                'dockerfile_sha256': file_sha(spec/'Dockerfile'),
                'judge_spec_sha256': sha(json.dumps(private_hashes, sort_keys=True).encode()),
                'runtime_files_sha256': runtime_hashes, 'dependency_revisions': pins,
                'controller_files_sha256': {name: file_sha(ROOT/name) for name in CONTROLLER_FILES},
                'lean_binary_sha256': file_sha(toolchain/'bin/lean'), 'base_image': BASE_IMAGE}
    environment_id = sha(json.dumps(identity, sort_keys=True).encode())
    output.mkdir(parents=True)
    for role in ['public', 'judge']:
        context = output/role
        context.mkdir()
        for name in RUNTIME_FILES:
            target = context/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/name, target)
        for parent in ['harness', 'harness/lean_tasks']:
            (context/parent/'__init__.py').write_text('')
        data = context/'data'
        for row in manifest['tasks']:
            task_id = row['id']
            copy_public(task_root/row['public'], data/'public'/task_id)
            if role == 'judge':
                for name in ['Expected.lean', 'package.json']:
                    target = data/'private'/task_id/name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(task_root/row['private']/name, target)
        shutil.copytree(spec, context/'protocol',
                        ignore=shutil.ignore_patterns('__pycache__', 'environment.lock.json'))
        release = {'schema': 'lean-core-evaluation-release/v1', 'environment_id': environment_id,
                   'role': role, 'platform': protocol['container']['platform'], 'task_ids': task_ids,
                   **identity, 'public_files_sha256': public_hashes}
        if role == 'judge':
            release['private_spec_files_sha256'] = private_hashes
        write_json(context/'release.json', release)
        dockerfile = (spec/'Dockerfile').read_text()+'\nCOPY release.json /opt/math-gym/release.json\n'
        (context/'Dockerfile').write_text(dockerfile)
        if role == 'public' and (data/'private').exists():
            raise ValueError('private judge data in public image context')
    deployment = {'schema': 'lean-core-evaluation-deployment/v1', 'environment_id': environment_id,
                  'platform': protocol['container']['platform'], 'protocol_sha256': protocol_sha,
                  'dataset_sha256': dataset_sha, 'toolchain': str(toolchain), 'dependencies': dependencies,
                  'dependency_revisions': pins, 'images': {}, 'contexts': str(output),
                  'base_image': BASE_IMAGE}
    deployment['controller_files_sha256'] = identity['controller_files_sha256']
    write_json(output/'deployment.json', deployment)
    return deployment


def build(release: Path):
    release = release.resolve()
    deployment = read(release/'deployment.json')
    env = {**os.environ, 'DOCKER_BUILDKIT': '0'}
    for role in ['public', 'judge']:
        tag = 'math-gym-15-'+role+':'+deployment['environment_id'][:16]
        command = ['docker', 'build', '--platform', deployment['platform'], '--build-arg',
                   'BASE_IMAGE='+deployment['base_image'], '-t', tag, str(release/role)]
        subprocess.run(command, env=env, check=True)
        details = json.loads(subprocess.check_output(['docker', 'image', 'inspect', tag], text=True))[0]
        actual_platform = details['Os']+'/'+details['Architecture']
        if actual_platform != deployment['platform']:
            raise ValueError('wrong Docker image architecture')
        deployment['images'][role] = {'tag': tag, 'id': details['Id']}
        write_json(release/'deployment.json', deployment)
    return deployment


def docker_command(deployment: dict, role: str, work: Path, command: list[str], extra_mounts=()):
    protocol_path = SPEC/'protocol.json'
    if deployment.get('research_overlay'):
        from harness.campaign.release import mounts
        protocol_path, frozen = mounts(deployment, role)
        extra_mounts = [*frozen, *extra_mounts]
    protocol = read(protocol_path)
    if deployment['protocol_sha256'] != file_sha(protocol_path):
        raise ValueError('protocol changed after environment freeze')
    if any(file_sha(ROOT/name) != digest for name, digest in deployment.get('controller_files_sha256', {}).items()):
        raise ValueError('controller changed after environment freeze; prepare a new release')
    image = deployment['images'][role]['id']
    actual = json.loads(subprocess.check_output(['docker', 'image', 'inspect', image], text=True))[0]
    if actual['Id'] != image or actual['Os']+'/'+actual['Architecture'] != deployment['platform']:
        raise ValueError('image identity mismatch')
    work = work.resolve()
    args = ['docker', 'run', '--rm', '-i', '--init', '--platform', deployment['platform'],
            '--network', 'none', '--read-only', '--cap-drop', 'ALL',
            '--security-opt', 'no-new-privileges', '--cpus', str(protocol['container']['cpus']),
            '--memory', protocol['container']['memory'], '--pids-limit', str(protocol['container']['pids_limit']),
            '--user', str(os.getuid())+':'+str(os.getgid()), '--tmpfs', '/tmp:rw,nosuid,nodev,size=1g,mode=1777',
            '--mount', 'type=bind,src='+str(work)+',dst=/work',
            '--mount', 'type=bind,src='+deployment['toolchain']+',dst=/opt/lean,readonly']
    for index, (name, path) in enumerate(sorted(deployment['dependencies'].items())):
        args += ['--mount', 'type=bind,src='+path+',dst=/opt/deps/'+name+',readonly',
                 '--env', 'GIT_CONFIG_KEY_'+str(index)+'=safe.directory',
                 '--env', 'GIT_CONFIG_VALUE_'+str(index)+'=/opt/deps/'+name]
    args += ['--env', 'GIT_CONFIG_COUNT='+str(len(deployment['dependencies']))]
    for source, target, readonly in extra_mounts:
        args += ['--mount', 'type=bind,src='+str(Path(source).resolve())+',dst='+target+(',readonly' if readonly else '')]
    return [*args, image, *command]


def doctor(release: Path, output: Path):
    deployment = read(release/'deployment.json')
    output.mkdir(parents=True, exist_ok=False)
    reports = {}
    for role in ['public', 'judge']:
        work = output/role
        work.mkdir()
        result = subprocess.run(docker_command(deployment, role, work, ['describe']),
                                text=True, capture_output=True, check=True)
        report = json.loads(result.stdout)
        if 'version 4.33.1,' not in report['lean_version']:
            raise ValueError('wrong Lean version inside container')
        if report['private_specs_present'] != (role == 'judge'):
            raise ValueError('public/private image boundary is incorrect')
        if report['environment_id'] != deployment['environment_id']:
            raise ValueError('environment identity mismatch')
        reports[role] = report
    write_json(output/'doctor.json', reports)
    return {role: {'lean_version': r['lean_version'], 'private_specs_present': r['private_specs_present']}
            for role, r in reports.items()}


def grade(release: Path, submissions: Path, output: Path, reference_control=False):
    deployment = read(release/'deployment.json')
    output.mkdir(parents=True, exist_ok=False)
    state = output/'runtime'
    results = output/'verification'
    state.mkdir(); results.mkdir()
    command = ['grade']+(['--reference-control'] if reference_control else [])
    args = docker_command(deployment, 'judge', state, command,
                          [(submissions, '/inputs', True), (results, '/results', False)])
    with (output/'judge.txt').open('w') as log:
        result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT)
    if not (results/'result.json').exists():
        raise RuntimeError('judge did not produce results; see '+str(output/'judge.txt'))
    summary = read(results/'result.json')
    summary.update(image_id=deployment['images']['judge']['id'], platform=deployment['platform'])
    write_json(output/'result.json', summary)
    return result.returncode, {key: value for key, value in summary.items() if key != 'tasks'}


def export_release(release: Path, output: Path):
    import gzip
    output.mkdir(parents=True, exist_ok=False)
    deployment = read(release/'deployment.json')
    shutil.copytree(release, output/'release', ignore=shutil.ignore_patterns('__pycache__'))
    portable = read(output/'release/deployment.json')
    portable.update(toolchain=None, dependencies={}, contexts='REPLACE_WITH_LOCAL_RELEASE_PATH')
    write_json(output/'release/deployment.json', portable)
    archive = output/'images.tar.gz'
    proc = subprocess.Popen(['docker', 'save', *[deployment['images'][r]['id'] for r in ['public', 'judge']]], stdout=subprocess.PIPE)
    with archive.open('wb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
            shutil.copyfileobj(proc.stdout, compressed, length=4*1024*1024)
    if proc.wait():
        raise RuntimeError('docker save failed')
    result = {'environment_id': deployment['environment_id'], 'archive': archive.name,
              'archive_sha256': file_sha(archive), 'bytes': archive.stat().st_size,
              'cache_or_credentials_included': False}
    write_json(output/'bundle.json', result)
    return result


def bind_cache(release: Path, dependencies: Path, toolchain: Path):
    deployment = read(release/'deployment.json')
    expected = read(release/'public/release.json')
    if file_sha(toolchain/'bin/lean') != expected['lean_binary_sha256']:
        raise ValueError('Linux Lean binary differs from the frozen release')
    paths = {}
    for name, revision in deployment['dependency_revisions'].items():
        path = (dependencies/name).resolve()
        actual = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
        if actual != revision:
            raise ValueError('wrong dependency revision: '+name)
        subprocess.run(['git', '-C', str(path), 'diff', '--quiet', 'HEAD'], check=True)
        paths[name] = str(path)
    deployment.update(toolchain=str(toolchain.resolve()), dependencies=paths, contexts=str(release.resolve()))
    write_json(release/'deployment.json', deployment)
    return {'environment_id': deployment['environment_id'], 'cache_paths_bound': len(paths)}


def prepare_toolchain(output: Path):
    output.mkdir(parents=True, exist_ok=True)
    protocol = read(SPEC/'protocol.json')
    archive = output/'lean-4.33.1-linux.tar.zst'
    if not archive.exists() or file_sha(archive) != protocol['environment']['lean_release_sha256']:
        subprocess.run(['curl', '--fail', '--location', '--retry', '3', '--output', str(archive),
            'https://github.com/leanprover/lean4/releases/download/v4.33.1/lean-4.33.1-linux.tar.zst'], check=True)
    if file_sha(archive) != protocol['environment']['lean_release_sha256']:
        raise ValueError('official Lean archive checksum mismatch')
    toolchain = output/'toolchain'
    if not (toolchain/'bin/lean').exists():
        toolchain.mkdir(exist_ok=True)
        subprocess.run(['tar', '-xf', str(archive), '--strip-components=1', '-C', str(toolchain)], check=True)
    if file_sha(toolchain/'bin/lean') != protocol['environment']['lean_binary_sha256']:
        raise ValueError('extracted Lean binary differs from the pinned Linux distribution')
    return toolchain


def fetch_sources(output: Path):
    from harness.lean_tasks.eval_cache import checkout_dependencies
    toolchain = prepare_toolchain(output)
    lock = ROOT / read(SUITE/'manifest.json')['tasks'][0]['public'] / 'lake-manifest.json'
    dependencies = output/'dependencies'
    pins = checkout_dependencies(lock, dependencies)
    return {'toolchain': str(toolchain.resolve()), 'dependencies': str(dependencies.resolve()), 'pins': pins}


def bootstrap_cache(release: Path, output: Path):
    toolchain = prepare_toolchain(output)
    dependencies = output/'dependencies'
    dependencies.mkdir(exist_ok=True)
    deployment = read(release/'deployment.json')
    command = ['docker', 'run', '--rm', '--platform', deployment['platform'], '--user', str(os.getuid())+':'+str(os.getgid()),
        '--env', 'HOME=/work', '--mount', 'type=bind,src='+str(output.resolve())+',dst=/work',
        '--mount', 'type=bind,src='+str(toolchain.resolve())+',dst=/opt/lean,readonly',
        '--mount', 'type=bind,src='+str(dependencies.resolve())+',dst=/opt/deps',
        '--entrypoint', 'python3', deployment['images']['public']['id'], '-m', 'harness.lean_tasks.eval_cache']
    subprocess.run(command, check=True)
    return bind_cache(release, dependencies, toolchain)


def collect(release: Path, runs: list[Path], output: Path):
    deployment = read(release/'deployment.json')
    tasks = read(release/'public/release.json')['task_ids']
    groups = {}
    for directory in runs:
        run = read(directory/'run.json')
        config = read(directory/'model-config.json')
        if sha(json.dumps(config, sort_keys=True).encode()) != run.get('model_config_sha256'):
            raise ValueError('model configuration changed after the run')
        if run['schema'] != 'lean-core-evaluation-model-run/v1':
            raise ValueError('input is not a model evaluation run')
        for key in ['environment_id', 'protocol_sha256', 'dataset_sha256', 'platform']:
            if run[key] != deployment[key]:
                raise ValueError('mixed evaluation environment: '+key)
        if run['public_image_id'] != deployment['images']['public']['id']:
            raise ValueError('mixed public Docker image ids')
        profile = {key: value for key, value in config.items() if key not in {
            'contributor', 'api_key_env', 'adapter_command', 'adapter_source_files'}}
        profile['adapter_source_hashes'] = sorted(run.get('adapter_files_sha256', {}).values())
        fingerprint = sha(json.dumps(profile, sort_keys=True).encode())
        group = groups.setdefault(fingerprint, {'model': run['model'], 'model_revision': run['model_revision'],
            'profile_sha256': fingerprint, 'profile': profile, 'tasks': {}, 'contributors': []})
        if run['contributor'] not in group['contributors']:
            group['contributors'].append(run['contributor'])
        grading = directory/'grading/result.json'
        graded = {row['task_id']: row for row in read(grading).get('tasks', [])} if grading.exists() else {}
        if grading.exists():
            receipt = read(grading)
            if receipt.get('reference_control') or receipt.get('image_id') != deployment['images']['judge']['id']:
                raise ValueError('reference control or mismatched judge image in model results')
            for key in ['environment_id', 'protocol_sha256', 'dataset_sha256']:
                if receipt.get(key) != deployment[key]:
                    raise ValueError('grading receipt differs from the run: '+key)
        for row in run['tasks']:
            task = row['task_id']
            if task not in tasks or row.get('attempt') != 1 or row.get('operator_proof_edits') != 0:
                raise ValueError('unknown task, repeated sample, or edited model proof')
            expected_task_hash = read(release/'public/release.json')['public_files_sha256'][task]['task.json']
            if row['task_sha256'] != expected_task_hash:
                raise ValueError('different public task package')
            if task in group['tasks']:
                raise ValueError('duplicate independent model/task attempt: '+task)
            if row['termination'] == 'infrastructure_error':
                score, status = None, 'infrastructure_error'
            elif not row['submission_present']:
                score, status = 0, 'no_submission'
            elif task in graded:
                record = graded[task]
                if record.get('submission_sha256') != row['submission_sha256']:
                    raise ValueError('graded submission does not match the model output')
                score, status = record['score'], record['status']
            else:
                score, status = None, 'awaiting_independent_grading'
            group['tasks'][task] = {'status': status, 'score': score, 'run': str(directory),
                                    'contributor': run['contributor']}
    rows = []
    for group in groups.values():
        for task in tasks:
            group['tasks'].setdefault(task, {'status': 'not_run', 'score': None})
        values = [group['tasks'][task]['score'] for task in tasks]
        group.update(accepted=sum(value == 100 for value in values), scored=sum(value is not None for value in values),
                     total_score=sum(values) if all(value is not None for value in values) else None,
                     mean_score=sum(values)/len(tasks) if all(value is not None for value in values) else None)
        rows.append(group)
    result = {'schema': 'lean-core-evaluation-comparison/v1', 'environment_id': deployment['environment_id'],
              'protocol_sha256': deployment['protocol_sha256'], 'task_count': len(tasks), 'models': rows}
    write_json(output, result)
    return {'models': len(rows), 'tasks_per_model': len(tasks), 'output': str(output)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--dependencies', type=Path, required=True)
    p.add_argument('--toolchain', type=Path, required=True)
    p = commands.add_parser('build')
    p.add_argument('--release', type=Path, required=True)
    p = commands.add_parser('doctor')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('tools')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('grade')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--submissions', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--reference-control', action='store_true')
    p = commands.add_parser('run')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--model', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--task', action='append', dest='task_ids')
    p = commands.add_parser('fetch')
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('export')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('bind-cache')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--dependencies', type=Path, required=True)
    p.add_argument('--toolchain', type=Path, required=True)
    p = commands.add_parser('bootstrap')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('collect')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--run', action='append', type=Path, required=True, dest='runs')
    p.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare(args.output, args.dependencies, args.toolchain)
    elif args.command == 'build':
        result = build(args.release)
    elif args.command == 'doctor':
        result = doctor(args.release, args.output)
    elif args.command == 'tools':
        args.output.mkdir(parents=True, exist_ok=False)
        raise SystemExit(subprocess.call(docker_command(read(args.release/'deployment.json'),
                                                       'public', args.output, ['serve'])))
    elif args.command == 'run':
        from harness.lean_tasks.eval_driver import run
        result = run(args.release, args.model, args.output, args.task_ids)
    elif args.command == 'fetch':
        result = fetch_sources(args.output)
    elif args.command == 'export':
        result = export_release(args.release, args.output)
    elif args.command == 'bind-cache':
        result = bind_cache(args.release, args.dependencies, args.toolchain)
    elif args.command == 'bootstrap':
        result = bootstrap_cache(args.release, args.output)
    elif args.command == 'collect':
        result = collect(args.release, args.runs, args.output)
    else:
        code, result = grade(args.release, args.submissions, args.output, args.reference_control)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        raise SystemExit(code)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
