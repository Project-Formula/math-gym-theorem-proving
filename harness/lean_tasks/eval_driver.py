"""Model-neutral Chat Completions controller for the offline Docker tool service."""
from __future__ import annotations

import json
import os
import queue
import re
import ssl
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from harness.lean_tasks.source import sha, write_json
from harness.lean_tasks.evaluation import SPEC, docker_command, read
from harness.lean_tasks.public_tools import clean_environment


class Worker:
    def __init__(self, deployment, output):
        self.log = (output/'container.txt').open('w')
        self.proc = subprocess.Popen(docker_command(deployment, 'public', output, ['serve']),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)
        self.queue = queue.Queue()
        self.sequence = 0

        def read_lines():
            for line in self.proc.stdout:
                self.queue.put(line)
            self.queue.put(None)
        threading.Thread(target=read_lines, daemon=True).start()
        try:
            self.ready = self.receive(1000)
            if self.ready.get('event') != 'ready':
                raise RuntimeError('public worker did not initialize')
        except Exception:
            self.close()
            raise

    def receive(self, timeout):
        try:
            line = self.queue.get(timeout=max(.01, timeout))
        except queue.Empty:
            raise TimeoutError('Docker worker deadline') from None
        if line is None:
            raise RuntimeError('Docker worker exited; see container.txt')
        return json.loads(line)

    def call(self, request, timeout=650):
        self.sequence += 1
        self.proc.stdin.write(json.dumps({'id': self.sequence, **request}, ensure_ascii=False)+'\n')
        self.proc.stdin.flush()
        response = self.receive(timeout)
        if response.get('id') != self.sequence:
            raise RuntimeError('Docker worker response id mismatch')
        return response

    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.write('{"op":"close"}\n'); self.proc.stdin.flush()
                self.proc.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                self.proc.terminate(); self.proc.wait(timeout=10)
        self.log.close()


def validate_model(config):
    allowed = {'schema', 'provider', 'base_url', 'model', 'model_revision', 'api_key_env',
               'max_output_tokens_per_response', 'request_fields', 'final_request_fields', 'contributor',
               'adapter_command', 'adapter_source_files'}
    if set(config)-allowed:
        raise ValueError('unknown model fields; keep actual API keys outside configuration')
    if config.get('provider') not in {'openai_chat', 'custom_adapter'}:
        raise ValueError('use an OpenAI-compatible endpoint or a canonical custom adapter')
    if config.get('base_url'):
        url = urllib.parse.urlsplit(config['base_url'])
        if (url.scheme != 'https' and not (url.scheme == 'http' and url.hostname in {'127.0.0.1', 'localhost'})) or url.username or url.password or url.query:
            raise ValueError('use HTTPS with the API key in an environment variable')
    elif config['provider'] == 'openai_chat':
        raise ValueError('set your official or relay base_url')
    if config['provider'] == 'custom_adapter':
        command = config.get('adapter_command')
        if not isinstance(command, list) or not command or not all(isinstance(x, str) and x for x in command):
            raise ValueError('adapter_command must be an argument array, not a shell command')
        if not config.get('adapter_source_files'):
            raise ValueError('record the adapter source files for reproducibility')
    for name in ['model', 'model_revision', 'api_key_env', 'contributor']:
        if not isinstance(config.get(name), str) or not config[name] or 'REPLACE_' in config[name]:
            raise ValueError('fill the exact model identity and contributor: '+name)
    if not re.fullmatch('[A-Z][A-Z0-9_]*', config['api_key_env']):
        raise ValueError('api_key_env must name an environment variable')
    reserved = {'model', 'messages', 'tools', 'tool_choice', 'max_tokens', 'stream', 'api_key'}
    for key in ['request_fields', 'final_request_fields']:
        if not isinstance(config.get(key, {}), dict) or reserved & config.get(key, {}).keys():
            raise ValueError('request fields cannot override the protocol or contain a key')
    cap = config.get('max_output_tokens_per_response', 65536)
    if type(cap) is not int or not 1 <= cap <= 65536:
        raise ValueError('invalid provider response-token hard limit')
    return config


def request_model(config, payload, key, timeout):
    if config['provider'] == 'custom_adapter':
        env = {**clean_environment(os.environ), config['api_key_env']: key}
        result = subprocess.run(config['adapter_command'], input=json.dumps(payload, ensure_ascii=False),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, timeout=timeout)
        if result.returncode:
            raise RuntimeError('model adapter exited with status '+str(result.returncode))
        if len(result.stdout.encode()) > 16*1024*1024:
            raise RuntimeError('model adapter response too large')
        return json.loads(result.stdout)
    try:
        import certifi
        context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        context = ssl.create_default_context()
    request = urllib.request.Request(config['base_url'].rstrip('/')+'/chat/completions',
        data=json.dumps(payload, ensure_ascii=False).encode(), method='POST',
        headers={'Authorization': 'Bearer '+key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, context=context, timeout=timeout) as response:
        data = response.read(16*1024*1024+1)
    if len(data) > 16*1024*1024:
        raise RuntimeError('provider response too large')
    return json.loads(data)


def solve_task(worker, task_id, config, protocol, output, key, request_fn=request_model):
    selected = worker.call({'op': 'select', 'task': task_id})
    if 'error' in selected:
        raise RuntimeError('task setup failed: '+str(selected['error']))
    initial = selected['result']
    directory = output/'tasks'/task_id
    private = directory/'provider-private'
    private.mkdir(mode=0o700)
    messages = [{'role': 'system', 'content': initial['system']},
                {'role': 'user', 'content': initial['prompt']}]
    write_json(directory/'model-input/messages.json', messages)
    limits = protocol['limits']
    started = time.monotonic()
    deadline = started+limits['wall_seconds']
    responses = tools = tokens = 0
    termination = 'model_finished_without_submission'
    submitted = None
    usage = []
    returned_models = set()
    final_text = ''
    try:
        while responses < limits['model_responses']:
            remaining = limits['output_tokens_total']-tokens
            if time.monotonic() >= deadline:
                termination = 'wall_budget'; break
            if remaining < 1:
                termination = 'output_token_budget'; break
            final = (responses == limits['model_responses']-1 or tools >= limits['tool_calls']-1 or
                     remaining <= limits['final_answer_reserved_tokens'] or
                     deadline-time.monotonic() < limits['final_answer_reserved_seconds'])
            cap = min(config.get('max_output_tokens_per_response', limits['output_tokens_per_response']),
                      limits['output_tokens_per_response'], remaining if final else remaining-limits['final_answer_reserved_tokens'])
            if cap < 1:
                termination = 'output_token_budget'; break
            notice = (f'Budget: response {responses+1}/{limits["model_responses"]}; '
                      f'{tools}/{limits["tool_calls"]} tool calls used; {tokens} output tokens used; '
                      f'{max(0,int(deadline-time.monotonic()))} seconds remain.')
            if final:
                notice += ' Final write-out phase: output one fenced lean block with the entire Task.lean. Tools are disabled.'
            fields = {**config.get('request_fields', {}), **(config.get('final_request_fields', {}) if final else {})}
            payload = {**fields, 'model': config['model'], 'messages': [*messages, {'role': 'user', 'content': notice}],
                       'tools': [{'type': 'function', 'function': tool} for tool in initial['tools']],
                       'tool_choice': 'none' if final else 'auto', 'max_tokens': cap, 'stream': False}
            # Always retain tools and provider reasoning fields in replay. The
            # private provider receipt is never included in shareable transcripts.
            response = request_fn(config, payload, key, max(1, deadline-time.monotonic()))
            write_json(private/f'{responses+1:04d}.json', response)
            completion = response.get('usage', {}).get('completion_tokens')
            if type(completion) is not int or completion < 0:
                raise RuntimeError('provider output-token accounting unavailable')
            tokens += completion; responses += 1; usage.append(response['usage'])
            print(json.dumps({'event': 'model_response', 'task_id': task_id, 'response': responses,
                              'output_tokens': tokens, 'tool_calls_used': tools}), flush=True)
            if response.get('model'):
                returned_models.add(response['model'])
            if tokens > limits['output_tokens_total']:
                raise RuntimeError('provider exceeded the declared output-token cap')
            if completion > cap:
                raise RuntimeError('provider exceeded the per-response output-token cap')
            if time.monotonic() >= deadline:
                termination = 'wall_budget'; break
            message = response['choices'][0]['message']
            if message.get('role') != 'assistant':
                raise RuntimeError('invalid provider assistant envelope')
            calls = message.get('tool_calls') or []
            if final and calls:
                raise RuntimeError('provider ignored disabled tool choice')
            messages.append(message)
            with (directory/'transcript.jsonl').open('a') as log:
                log.write(json.dumps({'turn': responses, 'notice': notice,
                    'assistant': {k: v for k, v in message.items() if k in {'role', 'content', 'tool_calls'}},
                    'usage': response['usage'], 'model': response.get('model')}, ensure_ascii=False)+'\n')
            if response['choices'][0].get('finish_reason') == 'length':
                messages[-1].pop('tool_calls', None)
                if final:
                    termination = 'final_response_truncated'; break
                messages.append({'role': 'user', 'content': 'The output limit was reached. Continue this attempt and submit a complete proof.'})
                continue
            for call in calls:
                if tools >= limits['tool_calls'] or time.monotonic() >= deadline:
                    messages.append({'role': 'tool', 'tool_call_id': call['id'],
                                     'content': json.dumps({'error': 'tool or wall-clock budget exhausted'})})
                    continue
                tools += 1
                try:
                    arguments = json.loads(call['function']['arguments'])
                    feedback = worker.call({'name': call['function']['name'], 'arguments': arguments},
                                           max(1, min(650, deadline-time.monotonic())))
                except (ValueError, KeyError) as error:
                    feedback = {'error': {'type': type(error).__name__, 'message': 'invalid tool arguments'}}
                if feedback.get('error', {}).get('type') in {'RuntimeError', 'TimeoutError', 'BrokenPipeError'}:
                    raise RuntimeError('public tool infrastructure failed: '+str(feedback['error']))
                result = feedback.get('result', feedback)
                messages.append({'role': 'tool', 'tool_call_id': call['id'], 'content': json.dumps(result, ensure_ascii=False)})
                if result.get('submitted'):
                    submitted = arguments['code']; termination = 'submitted'; break
            if submitted is not None:
                break
            if not calls:
                final_text = message.get('content') or ''
                blocks = re.findall(r'```(?:lean|lean4)\s*\n([\s\S]*?)```', final_text)
                if len(blocks) == 1:
                    submitted = blocks[0]; termination = 'submitted_final_code_block'
                break
        else:
            termination = 'response_budget'
    except Exception as error:
        termination = 'wall_budget' if isinstance(error, TimeoutError) and time.monotonic() >= deadline else 'infrastructure_error'
        write_json(directory/'error.json', {'type': type(error).__name__, 'message': str(error)[:1000]})
    if submitted is not None:
        submission = output/'submissions'/task_id/'Task.lean'
        submission.parent.mkdir(parents=True)
        submission.write_text(submitted)
    if final_text:
        (directory/'final-answer.md').write_text(final_text)
    result = {'schema': 'lean-core-evaluation-task-run/v1', 'task_id': task_id,
              'task_sha256': initial['task_sha256'], 'model': config['model'],
              'model_revision': config['model_revision'], 'contributor': config['contributor'],
              'attempt': 1, 'termination': termination, 'submission_present': submitted is not None,
              'submission_sha256': sha(submitted.encode()) if submitted is not None else None,
              'api_responses': responses, 'tool_calls': tools, 'output_tokens': tokens,
              'returned_models': sorted(returned_models),
              'elapsed_seconds': round(time.monotonic()-started, 3), 'operator_proof_edits': 0,
              'usage': usage}
    write_json(directory/'run.json', result)
    return result


def run(release: Path, model_file: Path, output: Path, task_ids=None):
    deployment = read(release/'deployment.json')
    config = validate_model(read(model_file))
    key = os.environ.get(config['api_key_env'])
    if not key:
        raise ValueError('set the configured API key environment variable')
    if key in json.dumps(config, ensure_ascii=False):
        raise ValueError('model configuration contains the actual credential; use only its environment variable name')
    protocol = read(SPEC/'protocol.json')
    tasks = task_ids or read(release/'public/release.json')['task_ids']
    if len(tasks) != len(set(tasks)) or not set(tasks) <= set(read(release/'public/release.json')['task_ids']):
        raise ValueError('unknown or duplicate assigned task')
    output.mkdir(parents=True, exist_ok=False)
    (output/'submissions').mkdir()
    write_json(output/'model-config.json', config)
    adapter_hashes = {}
    for name in config.get('adapter_source_files', []):
        path = Path(name)
        data = path.read_bytes()
        if key.encode() in data:
            raise ValueError('adapter source contains the actual credential; use the environment variable')
        adapter_hashes[str(path.resolve())] = sha(data)
    write_json(output/'adapter-files.json', adapter_hashes)
    results = []
    started_at = datetime.now(timezone.utc).isoformat()
    active_task = None
    def summary(state):
        return {'schema': 'lean-core-evaluation-model-run/v1', 'environment_id': deployment['environment_id'],
                'protocol_sha256': deployment['protocol_sha256'], 'dataset_sha256': deployment['dataset_sha256'],
                'public_image_id': deployment['images']['public']['id'], 'platform': deployment['platform'],
                'model_config_sha256': sha(json.dumps(config, sort_keys=True).encode()),
                'adapter_files_sha256': adapter_hashes, 'model': config['model'],
                'model_revision': config['model_revision'], 'contributor': config['contributor'],
                'attempt': 1, 'assigned_tasks': tasks, 'completed_runs': len(results), 'tasks': results,
                'dispatch_state': state, 'active_task': active_task, 'started_at': started_at,
                'created_at': datetime.now(timezone.utc).isoformat()}
    write_json(output/'run.inprogress.json', summary('initializing'))
    worker = Worker(deployment, output)
    state = 'completed'
    try:
        for task in tasks:
            active_task = task
            write_json(output/'run.inprogress.json', summary('solving'))
            result = solve_task(worker, task, config, protocol, output, key)
            results.append(result)
            active_task = None
            write_json(output/'run.inprogress.json', summary('running'))
            print(json.dumps({k: result[k] for k in ['task_id', 'termination', 'api_responses', 'tool_calls']}), flush=True)
            if result['termination'] == 'infrastructure_error':
                error_path = output/'tasks'/task/'error.json'
                error = read(error_path) if error_path.exists() else {}
                message = error.get('message', '')
                proc = getattr(worker, 'proc', None)
                if ('public tool infrastructure failed' in message or 'Docker worker' in message or
                        (proc is not None and proc.poll() is not None)):
                    state = 'blocked_public_worker'
                    break
                # An API failure does not damage the public Lean process or
                # the independent context for the next task. Do not resample
                # this task; preserve its unscored failure and continue.
    finally:
        worker.close()
    if state == 'completed' and any(row['termination'] == 'infrastructure_error' for row in results):
        state = 'completed_with_infrastructure_errors'
    final = summary(state)
    write_json(output/'run.inprogress.json', final)
    write_json(output/'run.json', final)
    return final
