"""Grade one ordinary Lean source against an immutable theorem and foundation."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from harness.lean_tasks.source import sha, write_json
from harness.lean_tasks.source import strip_comments
from harness.lean_tasks.package import ROOT, SUITE, task_directory

FORBIDDEN = re.compile(r'\b(?:sorry|admit|sorryAx|axiom|constant|unsafe|run_cmd|run_tac|'
                       r'elab|elab_rules|by_elab|run_elab|run_meta|eval_tactic|macro|macro_rules|syntax|initialize|builtin_initialize|'
                       r'implemented_by|extern|native_decide|importGraph|include_str)\b|#\s*eval\b')
MODULE = re.compile(r'(?:Foundation|Mathlib(?:\.[A-Za-z0-9_\u0027]+)*)\Z')


class InfrastructureError(RuntimeError):
    pass


def source_policy(source: str) -> list[str]:
    """Restrict submissions to ordinary source; the kernel check is independent."""
    try:
        clean = strip_comments(source)
    except ValueError as error:
        return [str(error)]
    problems = []
    for item in FORBIDDEN.finditer(clean):
        problems.append('forbidden source token: '+item.group())
    # All imports must form a literal top-of-file header. No plugins or local files.
    header = True
    has_foundation = False
    for line in clean.splitlines():
        line = line.strip()
        if not line:continue
        if re.match(r'(?:(?:public|private)\s+)?import\b', line):
            tokens = re.sub(r'^(?:(?:public|private)\s+)?import\s+', '', line).split()
            has_foundation = has_foundation or 'Foundation' in tokens
            if not header or not tokens or any(not MODULE.fullmatch(t) for t in tokens):
                problems.append('only literal Foundation/Mathlib imports are accepted')
        else:
            header = False
        # Quoted identifiers must not encode forbidden commands; Lean commands
        # themselves are literals, but disallow their use as escape spellings too.
    if not has_foundation:problems.append('the submission must import Foundation')
    return sorted(set(problems))


def load_task(public: Path, suite: Path = SUITE, *, check_template: bool = True) -> tuple[dict, Path, dict]:
    public = public.resolve()
    meta = json.loads((public/'task.json').read_text())
    parts = meta['id'].split('/')
    if len(parts) != 2 or any(not re.fullmatch('[a-z0-9-]+', p) for p in parts):
        raise InfrastructureError('invalid task id')
    private = task_directory(suite, meta['id'], 'private')
    fixed = json.loads((private/'package.json').read_text())
    if sha((public/'task.json').read_bytes()) != fixed['public_task_sha256']:
        raise InfrastructureError('task metadata differs from the maintainer manifest')
    for name, digest in meta['files_sha256'].items():
        if name=='Task.lean' and not check_template:
            # This file is the solver's editable submission, never the trusted
            # goal. Expected.lean remains immutable on the judging side.
            continue
        p = public/name
        if p.is_symlink() or not p.is_file() or sha(p.read_bytes()) != digest:
            raise InfrastructureError('changed fixed public file: '+name)
    if sha((private/'Expected.lean').read_bytes()) != fixed['expected_sha256']:
        raise InfrastructureError('changed trusted expected statement')
    return meta, private, fixed


def dependency_environment(project: Path, lake: Path) -> tuple[dict, dict]:
    lock = json.loads((project/'lake-manifest.json').read_text())
    pins, libs = {}, []
    for dep in lock['packages']:
        if dep['type'] != 'git':raise InfrastructureError('unpinned dependency')
        path = (project/'.lake/packages'/dep['name']).resolve()
        head = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
        if head != dep['rev']:raise InfrastructureError('dependency revision mismatch: '+dep['name'])
        subprocess.run(['git', '-C', str(path), 'diff', '--quiet', 'HEAD'], check=True)
        extra = subprocess.check_output(['git', '-C', str(path), 'ls-files', '--others',
                                         '--exclude-standard', '--', '*.lean'], text=True)
        if extra.strip():raise InfrastructureError('untracked dependency Lean source')
        lib = path/'.lake/build/lib/lean'
        if dep['name']=='mathlib' and not lib.is_dir():
            raise InfrastructureError('missing prebuilt Mathlib cache: '+str(lib))
        pins[dep['name']] = dep['rev']
        if lib.is_dir():libs.append(str(lib))
    env = dict(os.environ)
    env.update(PATH=str(lake.parent)+os.pathsep+env.get('PATH', ''),
               LEAN_PATH=os.pathsep.join(libs), LEAN_NUM_THREADS='2')
    return env, pins



def grade(public: Path, submission: Path, output: Path, lake: Path, *,
          suite: Path = SUITE, timeout: int = 1800, reference: bool = False) -> dict:
    from harness.lean_tasks.batch import grade_many
    return grade_many([{'public': public, 'submission': submission, 'output': output,
                        'reference': reference}], lake, suite=suite, timeout=timeout)[0]
