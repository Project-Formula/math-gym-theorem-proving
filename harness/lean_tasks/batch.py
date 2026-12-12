"""One resident Lean frontend, one shared Mathlib import, fresh task environments."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from harness.lean_tasks.source import sha, split_header, write_json
from harness.lean_tasks.grade import InfrastructureError, dependency_environment, load_task, source_policy
from harness.lean_tasks.package import ROOT, SUITE, corpus_project_directory


def grade_many(entries: list[dict], lake: Path, *, suite: Path = SUITE, timeout: int = 1800,
               on_result=None, base_modules=None, workspace: Path | None = None) -> list[dict]:
    lake, suite = lake.resolve(), suite.resolve()
    runtime_root = (workspace or ROOT).resolve()
    lean = lake.parent/'lean'
    batch = runtime_root/'.runtime/lean-taskpacks/batches'/uuid.uuid4().hex
    batch.mkdir(parents=True)
    worker = ROOT/'harness/lean_tasks/Worker.lean'
    shutil.copyfile(worker, batch/'Worker.lean')
    implementation = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in [
        worker, Path(__file__), ROOT/'harness/lean_tasks/grade.py']}
    prepared, results, requests = [], [], []
    shared_env, pins, pool = None, None, None
    def finish(item, status, score, **more):
        r = item['result']
        r.update(status=status, score=score, finished_at=datetime.now(timezone.utc).isoformat(), **more)
        write_json(item['output']/'result.json', r)
        if on_result:on_result(r)
        return r
    for entry in entries:
        public, submission, output = [Path(entry[k]).resolve() for k in ['public','submission','output']]
        if output.exists():raise ValueError('use a new result directory: '+str(output))
        output.mkdir(parents=True)
        r = {'schema': 'lean-core-grade/v2', 'status': 'preparing', 'score': None,
             'started_at': datetime.now(timezone.utc).isoformat(), 'model_calls': 0,
             'commands': [], 'implementation_sha256': implementation,
             'submission_kind': 'maintainer_reference' if entry.get('reference') else 'candidate',
             'shared_worker_batch': batch.name, 'mathlib_imports_per_batch': 0}
        item = {'output': output, 'result': r};results.append(r)
        try:
            meta, private, fixed = load_task(public, suite, check_template=False)
            r.update(task_id=meta['id'], target=meta['target'],
                     public_task_sha256=sha((public/'task.json').read_bytes()),
                     expected_sha256=fixed['expected_sha256'])
            if submission.is_symlink() or not submission.is_file():
                finish(item, 'rejected_source', 0, reasons=['submit one ordinary Lean file']);continue
            source = submission.read_text()
            r['submission_sha256'] = sha(source.encode())
            if entry.get('reference') and r['submission_sha256'] != fixed['reference_sha256']:
                raise InfrastructureError('private reference has changed')
            rejected = source_policy(source)
            if rejected:
                finish(item, 'rejected_source', 0, reasons=rejected);continue
            project = corpus_project_directory(runtime_root, fixed['corpus_project'])
            if shared_env is None:
                shared_env, pins = dependency_environment(project, lake)
                pool = project/'.lake/packages'
                version = subprocess.check_output([str(lean), '--version'], text=True).strip()
                if 'version 4.33.1,' not in version:raise InfrastructureError('wrong Lean version: '+version)
                (batch/'lean-version.txt').write_text(version+'\n')
            locked = {p['name']:p['rev'] for p in json.loads((public/'lake-manifest.json').read_text())['packages']}
            if locked != pins:raise InfrastructureError('task dependency lock differs from the shared environment')
            r.update(dependency_revisions=pins, lean_version=(batch/'lean-version.txt').read_text().strip())
            # This cache key ignores prose edits and reference proofs. It only
            # changes when the public mathematical basis or pinned runtime changes.
            key = sha((meta['files_sha256']['Foundation.lean']+str(lean)+
                       str(lean.stat().st_mtime_ns)+json.dumps(pins,sort_keys=True)).encode())[:24]
            cache = runtime_root/'.runtime/lean-taskpacks/public-cache'/meta['id']/key
            lib = cache/'lib/lean';lib.mkdir(parents=True,exist_ok=True)
            stamp = cache/'ready.json'
            cached = False
            if stamp.exists():
                saved = json.loads(stamp.read_text())
                cached = bool(saved['artifacts']) and all((cache/n).is_file() and sha((cache/n).read_bytes())==h
                                                          for n,h in saved['artifacts'].items())
            if not cached:
                for p in lib.glob('Foundation.*'):p.unlink()
            r['reused_public_object_cache'] = cached
            source_dir = batch/meta['id'];source_dir.mkdir(parents=True)
            body_files = {}
            for name, text in [('Foundation', (public/'Foundation.lean').read_text()),
                               ('Expected', (private/'Expected.lean').read_text()), ('Submission', source)]:
                _, body = split_header(text)
                path = source_dir/(name+'Body.lean');path.write_text(body)
                body_files[name.lower()+'_body'] = str(path)
            request = {**body_files, 'id':meta['id'], 'output':str(output),
                       'foundation_object':str(lib/'Foundation.olean'), 'target':meta['target'],
                       'expected_target':fixed['expected_target'],
                       'original_target':fixed['original_target'] if entry.get('reference') else None}
            requests.append(request)
            item.update(public=public, meta=meta, cache=cache, lib=lib, stamp=stamp, pool=pool,
                        fixed=fixed, request=request)
            prepared.append(item)
            write_json(output/'result.json',r)
        except (InfrastructureError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            finish(item, 'infrastructure_error', None, error=str(error))
    if not requests:return results
    for item in prepared:
        item['result']['mathlib_imports_per_batch']=int('Mathlib' in (base_modules or ['Mathlib','Batteries.Tactic.Alias']))
    write_json(batch/'request.json', {'base_modules':base_modules or ['Mathlib','Batteries.Tactic.Alias'], 'tasks':requests})
    argv = [str(lean),'--run',str(batch/'Worker.lean'),str(batch/'request.json')]
    completed = set();started = time.monotonic();active=None;deadline=started+timeout
    def collect(item):
        output,r = item['output'],item['result']
        native = json.loads((output/'native-result.json').read_text())
        artifacts = {str(p.relative_to(item['cache'])):sha(p.read_bytes()) for p in item['lib'].glob('Foundation.*')}
        if artifacts and native['status'] not in {'foundation_error','worker_error'}:
            write_json(item['stamp'],{'foundation_sha256':item['meta']['files_sha256']['Foundation.lean'],
                                     'artifacts':artifacts})
            # Solver-visible caches contain only Foundation, never Expected or a reference.
            pkg = item['public']/'.lake/packages';pkg.mkdir(parents=True,exist_ok=True)
            for name in pins:
                link=pkg/name
                if not link.exists():link.symlink_to((item['pool']/name).resolve(),target_is_directory=True)
            visible = item['public']/'.lake/build/lib/lean';visible.mkdir(parents=True,exist_ok=True)
            for p in item['lib'].glob('Foundation.*'):
                link=visible/p.name
                if link.is_symlink():link.unlink()
                elif link.exists():
                    if sha(link.read_bytes())==sha(p.read_bytes()):continue
                    link.unlink()
                link.symlink_to(p)
        r['native_result_sha256']=sha((output/'native-result.json').read_bytes())
        if (output/'audit.json').exists():r['audit_sha256']=sha((output/'audit.json').read_bytes())
        r['logs_sha256']={p.name:sha(p.read_bytes()) for p in output.glob('*.txt')}
        r['commands']=[{'label':'resident-lean-frontend-and-kernel-audit','argv':argv,
                        'shared_process':True, 'elapsed_ms':native.get('elapsed_ms')}]
        if native['status'] in {'foundation_error','expected_error','worker_error'}:
            finish(item,'infrastructure_error',None,native=native)
        else:
            finish(item,native['status'],100 if native['status']=='accepted' else 0,native=native)
    with (batch/'worker.txt').open('w') as log:
        proc=subprocess.Popen(argv,cwd=runtime_root,env=shared_env,stdout=log,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            for i,item in enumerate(prepared):
                if i not in completed and (item['output']/'native-result.json').exists():
                    collect(item);completed.add(i)
            current=next((i for i,item in enumerate(prepared) if i not in completed and (item['output']/'progress.json').exists()),None)
            if current != active:
                active=current;deadline=time.monotonic()+timeout
            if time.monotonic()>deadline:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                break
            time.sleep(.25)
        exit_code=proc.wait()
    for i,item in enumerate(prepared):
        if i in completed:continue
        if (item['output']/'native-result.json').exists():collect(item)
        else:finish(item,'infrastructure_error',None,error='resident worker stopped',
                    worker_exit_code=exit_code,worker_log=str(batch/'worker.txt'))
    return results
