"""Offline public tools and private-spec grading inside the fixed evaluation image."""
from __future__ import annotations

import argparse
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from harness.lean_tasks.source import sha, split_header, write_json
from harness.lean_tasks import batch
from harness.lean_tasks.grade import dependency_environment, source_policy
from harness.lean_tasks.package import ROOT, SUITE
from harness.lean_tasks.public_tools import TOOLS, VisibleWorkspace, clean_environment, copy_public, initial_prompt


PROTOCOL = ROOT / 'eval/protocol.json'


def load_protocol():
    return json.loads(PROTOCOL.read_text())


def prepare_public(canonical: Path, destination: Path):
    meta, visible = copy_public(canonical, destination)
    packages = destination / '.lake/packages'
    packages.mkdir(parents=True)
    for package in json.loads((destination/'lake-manifest.json').read_text())['packages']:
        (packages/package['name']).symlink_to('/opt/deps/'+package['name'], target_is_directory=True)
    return meta, visible


def statement_body(source: str, namespace: str) -> str:
    """Rename the trusted template's outer Task namespace for comparison."""
    _, body = split_header(source)
    opening = re.compile(r'^(\s*namespace )(?P<name>Task(?:\.[A-Za-z0-9_]+)*)(?=[ \t]*$)', re.M)
    scopes = list(opening.finditer(body))
    if len(scopes) != 1:
        raise ValueError('expected one outer Task namespace in the trusted template')
    name = scopes[0]['name']
    closing = re.compile(r'^(\s*end )'+re.escape(name)+r'(?=[ \t]*$)', re.M)
    replacement = namespace + name.removeprefix('Task')
    if len(list(closing.finditer(body))) != 1:
        raise ValueError('trusted template does not close its Task namespace')
    body = opening.sub(lambda match: match[1]+replacement, body)
    return closing.sub(lambda match: match[1]+replacement, body)


class SharedCompiler:
    def __init__(self, work: Path, public: Path):
        self.work = work
        self.count = 0
        self.current = None
        self.messages = queue.Queue()
        env, _ = dependency_environment(public, Path('/opt/lean/bin/lake'))
        self.proc = subprocess.Popen(
            ['/opt/lean/bin/lean', '--run', str(ROOT/'harness/lean_tasks/EvalPublicSession.lean')],
            cwd=work, env=clean_environment(env), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, bufsize=1)

        def read():
            with (work/'lean-server.txt').open('w') as log:
                for line in self.proc.stdout:
                    log.write(line); log.flush()
                    if line.startswith('@@CORE20@@'):
                        self.messages.put(json.loads(line[len('@@CORE20@@'):]))
                    elif line.startswith('PANIC at '):
                        self.messages.put({'event': 'panic', 'message': line.strip()})
            self.messages.put({'event': 'exit', 'code': self.proc.wait()})
        threading.Thread(target=read, daemon=True).start()
        ready = self.receive(time.monotonic()+900)
        if ready.get('event') != 'ready':
            raise RuntimeError('shared public Lean initialization failed')

    def receive(self, deadline):
        try:
            return self.messages.get(timeout=max(.01, deadline-time.monotonic()))
        except queue.Empty:
            raise TimeoutError('public Lean check exceeded its deadline') from None

    def select(self, task_id, public, output):
        foundation = split_header((public/'Foundation.lean').read_text())[1]
        spec = statement_body((public/'Task.lean').read_text(), 'PublicExpected')
        directory = output/'compiler'
        directory.mkdir()
        (directory/'FoundationBody.lean').write_text(foundation)
        (directory/'SpecificationBody.lean').write_text(spec)
        target = json.loads((public/'task.json').read_text())['target']
        config = {'foundation_body': str(directory/'FoundationBody.lean'),
                  'specification_body': str(directory/'SpecificationBody.lean'), 'target': target,
                  'expected_target': 'PublicExpected.'+target.removeprefix('Task.'),
                  'original_target': None}
        self.current = (task_id, output, config)

    def prime_task(self):
        # The resident process elaborates the fixed foundation and statement on
        # its first request. Use a separate empty body to keep that cost out of
        # the model's first check, including after an eviction. No candidate code.
        task_id, output, config = self.current
        directory = output/'compiler'/'warmup'
        directory.mkdir()
        body = directory/'Empty.lean'
        body.write_text('')
        self.proc.stdin.write(json.dumps({'task': task_id, 'config': config,
            'body': str(body), 'output': str(directory)})+'\n')
        self.proc.stdin.flush()
        result = self.receive(time.monotonic() + 600)
        if (result.get('event') != 'check' or result.get('task') != task_id
                or result.get('compiled') is not True or result.get('accepted') is not False):
            raise RuntimeError('public task failed its empty-body control')

    def check(self, code, deadline):
        rejected = [reason for reason in source_policy(code) if reason not in {
            'forbidden source token: sorry', 'forbidden source token: admit'}]
        if rejected:
            return {'compiled': False, 'accepted': False, 'source_errors': rejected}
        task_id, output, config = self.current
        self.count += 1
        directory = output/'checks'/f'{self.count:04d}'
        directory.mkdir(parents=True)
        (directory/'Task.lean').write_text(code)
        (directory/'Body.lean').write_text(split_header(code)[1])
        self.proc.stdin.write(json.dumps({'task': task_id, 'config': config,
            'body': str(directory/'Body.lean'), 'output': str(directory)})+'\n')
        self.proc.stdin.flush()
        try:
            result = self.receive(min(deadline, time.monotonic()+load_protocol()['limits']['lean_check_seconds']))
        except TimeoutError:
            self.close()
            raise
        write_json(directory/'feedback.json', result)
        if result.get('event') != 'check':
            raise RuntimeError('public compiler stopped: '+str(result.get('message', result)))
        return {key: value for key, value in result.items() if key != 'event'}

    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.write('{"quit":true}\n'); self.proc.stdin.flush()
                self.proc.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                self.proc.terminate(); self.proc.wait(timeout=5)


def describe():
    release = json.loads((ROOT/'release.json').read_text())
    if not Path('/opt/deps/mathlib/.lake/build/lib/lean/Mathlib.olean').is_file():
        raise ValueError('fixed Mathlib cache is missing; run bootstrap or bind-cache first')
    return {**release, 'lean_version': subprocess.check_output(
        ['/opt/lean/bin/lean', '--version'], text=True).strip(),
        'os': sys.platform, 'private_specs_present': (SUITE/'private').exists()}


def tool_deadline(limits, state, request):
    # A public research worker may be idle (or recreated) between tool calls.
    # Only the host owns the persistent attempt clock. Legacy 2h runs stay fixed.
    if 'active_seconds' in limits:
        seconds = request.get('active_seconds')
        if type(seconds) not in (int, float) or not 0 < seconds <= min(
                limits['active_seconds'], limits['lean_check_seconds']):
            raise ValueError('invalid active tool budget')
        return time.monotonic() + seconds
    if time.monotonic() >= state['deadline']:
        raise TimeoutError('task wall-clock limit reached')
    return state['deadline']


def serve(work: Path):
    release = describe()
    if release['role'] != 'public':
        raise ValueError('use the public image for model tools')
    protocol = load_protocol()
    task_ids = release['task_ids']
    bootstrap = work/'bootstrap'
    prepare_public(SUITE/'public'/task_ids[0], bootstrap)
    research = 'active_seconds' in protocol['limits']
    # Reading a file or searching the library does not require importing Mathlib.
    compiler = None if research else SharedCompiler(work, bootstrap)
    state = None
    seen = set()
    print(json.dumps({'event': 'ready', 'release': release, 'tools': TOOLS}), flush=True)
    try:
        for line in sys.stdin:
            if len(line.encode()) > 1_000_000:
                raise ValueError('request too large')
            request = json.loads(line)
            response = {'id': request.get('id')}
            try:
                if request.get('op') == 'close':
                    break
                if request.get('op') == 'select':
                    requested = request['task']
                    if requested not in task_ids or requested in seen or (research and seen):
                        raise ValueError('unknown or repeated independent task')
                    task_id = requested
                    seen.add(task_id)
                    directory = work/'tasks'/task_id
                    directory.mkdir(parents=True)
                    canonical = SUITE/'public'/task_id
                    public = directory/'environment'
                    prepare_public(canonical, public)
                    _, visible = copy_public(canonical, directory/'model-input/public')
                    write_json(directory/'model-input/visible-files.json', visible)
                    prompt = initial_prompt(directory, visible)
                    (directory/'model-input/prompt.md').write_text(prompt)
                    if compiler is not None:
                        compiler.select(task_id, public, directory)
                    workspace = VisibleWorkspace(directory, compiler, Path('/opt/deps/mathlib'))
                    state = {'workspace': workspace, 'tool_calls': 0, 'directory': directory}
                    if 'active_seconds' not in protocol['limits']:
                        state['deadline'] = time.monotonic() + protocol['limits']['wall_seconds']
                    response['result'] = {'task': task_id, 'prompt': prompt,
                        'system': (ROOT/'eval/system-prompt.txt').read_text(),
                        'task_sha256': sha((canonical/'task.json').read_bytes()), 'tools': TOOLS}
                elif research and request.get('op') == 'prepare_check':
                    if state is None or compiler is not None:
                        raise ValueError('expected a fresh research task')
                    compiler = SharedCompiler(work, bootstrap)
                    compiler.select(task_id, public, directory)
                    compiler.prime_task()
                    state['workspace'].compiler = compiler
                    response['result'] = {'ready': True}
                else:
                    if state is None or state['workspace'].submitted:
                        raise ValueError('select an unsubmitted task first')
                    if state['tool_calls'] >= protocol['limits']['tool_calls']:
                        raise ValueError('tool quota exhausted')
                    if request.get('name') == 'check_lean' and compiler is None:
                        raise RuntimeError('research compiler has not been initialized')
                    deadline = tool_deadline(protocol['limits'], state, request)
                    state['tool_calls'] += 1
                    response['result'] = state['workspace'].execute(
                        request['name'], request['arguments'], deadline)
                    with (state['directory']/'tools.jsonl').open('a') as log:
                        log.write(json.dumps({'request': request, 'response': response}, ensure_ascii=False)+'\n')
            except Exception as error:
                response['error'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
            print(json.dumps(response, ensure_ascii=False), flush=True)
    finally:
        if compiler is not None:
            compiler.close()


def grade(submissions: Path, output: Path, work: Path, reference_control=False):
    release = describe()
    if release['role'] != 'judge':
        raise ValueError('use the judge image for final grading')
    state = work/'judge-state'
    state.mkdir()
    suite = state/'tasks'
    entries = []
    for task_id in release['task_ids']:
        public = suite/'public'/task_id
        prepare_public(SUITE/'public'/task_id, public)
        private = suite/'private'/task_id
        private.mkdir(parents=True)
        for name in ['Expected.lean', 'package.json']:
            shutil.copyfile(SUITE/'private'/task_id/name, private/name)
        fixed = json.loads((private/'package.json').read_text())
        stub = state/fixed['corpus_project']
        stub.mkdir(parents=True)
        shutil.copyfile(public/'lake-manifest.json', stub/'lake-manifest.json')
        (stub/'.lake').mkdir()
        (stub/'.lake/packages').symlink_to('/opt/deps', target_is_directory=True)
        entries.append({'public': public, 'submission': submissions/task_id/'Task.lean',
                        'output': output/task_id})
    results = batch.grade_many(entries, Path('/opt/lean/bin/lake'), suite=suite, workspace=state)
    summary = {'schema': 'lean-core-evaluation-grade/v1', 'environment_id': release['environment_id'],
               'protocol_sha256': release['protocol_sha256'], 'dataset_sha256': release['dataset_sha256'],
               'reference_control': reference_control, 'tasks': results, 'total': len(results),
               'accepted': sum(result['score'] == 100 for result in results),
               'infrastructure_errors': sum(result['score'] is None for result in results)}
    write_json(output/'result.json', summary)
    print(json.dumps({key: value for key, value in summary.items() if key != 'tasks'}), flush=True)
    return 2 if summary['infrastructure_errors'] else 0 if summary['accepted'] == summary['total'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['describe', 'serve', 'grade'])
    parser.add_argument('--work', type=Path, default=Path('/work'))
    parser.add_argument('--submissions', type=Path, default=Path('/inputs'))
    parser.add_argument('--output', type=Path, default=Path('/results'))
    parser.add_argument('--reference-control', action='store_true')
    args = parser.parse_args()
    if args.command == 'describe':
        print(json.dumps(describe(), ensure_ascii=False))
    elif args.command == 'serve':
        serve(args.work)
    else:
        raise SystemExit(grade(args.submissions, args.output, args.work, args.reference_control))


if __name__ == '__main__':
    main()
