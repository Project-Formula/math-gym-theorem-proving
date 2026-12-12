"""Public-only Lean tools shared by the standardized Docker evaluation runtime."""
from __future__ import annotations
import json,os,queue,re,shutil,subprocess,threading,time
from pathlib import Path
from harness.lean_tasks.source import sha,split_header,write_json
from harness.lean_tasks.grade import source_policy,dependency_environment
from harness.lean_tasks.package import ROOT

def tool(name,description,properties):
    return {'name':name,'description':description,'parameters':{'type':'object',
            'properties':properties,'required':list(properties),'additionalProperties':False}}


S={'type':'string'};I={'type':'integer'}

S={'type':'string'};I={'type':'integer'}

TOOLS=[tool('read_file','Read a model-visible public task file or a pinned Mathlib .lean source. Paths are /task/NAME or /library/Mathlib/RELATIVE. No other paths are available.',{'path':S,'start_line':I,'end_line':I}),
       tool('search_mathlib','Literal text search of the pinned Mathlib Lean sources. No network or other repositories.',{'query':S,'limit':I}),
       tool('check_lean','Check a full proposed Task.lean in the public-only fixed Lean environment. Partial proofs can be checked; acceptance requires no holes and the unchanged theorem. The compiler remains resident.',{'code':S}),
       tool('submit_proof','Submit your final complete Task.lean, including any helper lemmas. Ends this single attempt; the independent verifier grades the exact submitted bytes.',{'code':S})]


def clean_environment(env):
    return {k:v for k,v in env.items()if not re.search(r'api.?key|token|secret|password|credential',k,re.I)}


def copy_public(public: Path,destination: Path):
    meta=json.loads((public/'task.json').read_text())
    destination.mkdir(parents=True,exist_ok=False)
    visible={}
    for name in [*meta['files_sha256'],'task.json']:
        p=public/name
        if p.is_symlink()or not p.is_file():raise ValueError('invalid public package file')
        if name!='task.json'and sha(p.read_bytes())!=meta['files_sha256'][name]:raise ValueError('public package changed')
        q=destination/name;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
        visible['/task/'+name]={'sha256':sha(q.read_bytes()),'bytes':q.stat().st_size}
    return meta,visible


class PublicCompiler:
    def __init__(self,run: Path,public: Path,lake: Path,session_name='compiler'):
        self.run=run;self.count=max([0,*[int(p.name)for p in (run/'checks').glob('*')if p.is_dir()and p.name.isdigit()]])
        self.messages=queue.Queue();self.ready=False
        runtime=run/session_name;runtime.mkdir()
        foundation=split_header((public/'Foundation.lean').read_text())[1]
        body=split_header((public/'Task.lean').read_text())[1]
        if body.count('namespace Task\n')!=1 or body.count('end Task\n')!=1:raise ValueError('unsupported public task scope')
        spec=body.replace('namespace Task\n','namespace PublicExpected\n',1).replace('end Task\n','end PublicExpected\n',1)
        (runtime/'FoundationBody.lean').write_text(foundation)
        (runtime/'SpecificationBody.lean').write_text(spec)
        target=json.loads((public/'task.json').read_text())['target']
        write_json(runtime/'config.json',{'foundation_body':str((runtime/'FoundationBody.lean').resolve()),
                  'specification_body':str((runtime/'SpecificationBody.lean').resolve()),'target':target,
                  'expected_target':'PublicExpected.'+target.removeprefix('Task.'),'original_target':None})
        env,pins=dependency_environment(public,lake)
        self.pins=pins
        env=clean_environment(env)
        shutil.copyfile(ROOT/'harness/lean_tasks/PublicSession.lean',runtime/'PublicSession.lean')
        self.proc=subprocess.Popen([str(lake.parent/'lean'),'--run',str(runtime/'PublicSession.lean'),str(runtime/'config.json')],
                    cwd=public,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        def reader():
            with(runtime/'server.txt').open('w')as log:
                for line in self.proc.stdout:
                    log.write(line);log.flush()
                    if line.startswith('@@PUBLIC_LEAN@@'):
                        self.messages.put(json.loads(line[len('@@PUBLIC_LEAN@@'):]))
            self.messages.put({'event':'process_exit','exit_code':self.proc.wait()})
        threading.Thread(target=reader,daemon=True).start()
    def wait_message(self,deadline):
        while time.monotonic()<deadline:
            try:return self.messages.get(timeout=min(1,max(.01,deadline-time.monotonic())))
            except queue.Empty:continue
        raise TimeoutError('public Lean check deadline')
    def check(self,code,deadline):
        rejected=[x for x in source_policy(code)if x not in {'forbidden source token: sorry','forbidden source token: admit'}]
        if rejected:return {'compiled':False,'accepted':False,'source_errors':rejected}
        if not self.ready:
            message=self.wait_message(deadline)
            if message.get('event')!='ready':raise RuntimeError('public compiler initialization failed')
            self.ready=True
        self.count+=1;folder=self.run/'checks'/f'{self.count:03d}';folder.mkdir(parents=True)
        (folder/'Task.lean').write_text(code)
        try:body=split_header(code)[1]
        except ValueError:return {'compiled':False,'accepted':False,'source_errors':['missing import header']}
        (folder/'Body.lean').write_text(body)
        self.proc.stdin.write(json.dumps({'body':str((folder/'Body.lean').resolve()),'output':str(folder.resolve())})+'\n');self.proc.stdin.flush()
        message=self.wait_message(deadline)
        if message.get('event')!='check':raise RuntimeError('public compiler stopped')
        write_json(folder/'feedback.json',message)
        return {k:v for k,v in message.items()if k!='event'}
    def close(self):
        if self.proc.poll()is None:
            try:self.proc.stdin.write('{"quit":true}\n');self.proc.stdin.flush();self.proc.wait(timeout=5)
            except (OSError,subprocess.TimeoutExpired):self.proc.terminate();self.proc.wait(timeout=5)


class VisibleWorkspace:
    def __init__(self,run,compiler,mathlib):
        self.run=run;self.compiler=compiler;self.public=run/'model-input/public';self.mathlib=mathlib.resolve()
        self.allowed=json.loads((self.public/'task.json').read_text())['files_sha256']
        self.submitted=False
    def read(self,path,start,end):
        if '..'in Path(path).parts:raise ValueError('path not visible')
        if path.startswith('/task/')and path[len('/task/'):]in{*self.allowed,'task.json'}:
            p=self.public/path[len('/task/'):]
        elif path.startswith('/library/Mathlib/'):
            p=(self.mathlib/'Mathlib'/path[len('/library/Mathlib/'):]).resolve()
            if not p.is_relative_to(self.mathlib/'Mathlib')or p.suffix!='.lean':raise ValueError('path not visible')
        else:raise ValueError('path not visible')
        if not p.is_file()or p.is_symlink():raise ValueError('path not visible')
        lines=p.read_text().splitlines();start=max(1,int(start));end=min(int(end),start+299)
        return {'path':path,'start_line':start,'total_lines':len(lines),'text':'\n'.join(lines[start-1:end])[:25000]}
    def execute(self,name,args,deadline):
        if not isinstance(args,dict):raise ValueError('invalid tool arguments')
        spec=next((t for t in TOOLS if t['name']==name),None)
        if spec is None or set(args)!=set(spec['parameters']['required']):raise ValueError('invalid tool arguments')
        if name=='read_file':return self.read(args['path'],args['start_line'],args['end_line'])
        if name=='search_mathlib':
            query=args['query'];limit=max(1,min(30,int(args['limit'])))
            if not isinstance(query,str)or not 1<=len(query)<=200:raise ValueError('query length')
            p=subprocess.Popen(['rg','--fixed-strings','--line-number','--glob','*.lean','--',query,str(self.mathlib/'Mathlib')],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
            lines=[]
            try:
                for line in p.stdout:
                    lines.append(line.replace(str(self.mathlib/'Mathlib'),'/library/Mathlib').rstrip())
                    if len(lines)>=limit:break
            finally:
                if p.poll()is None:p.terminate()
                p.wait()
            return {'matches':lines}
        code=args['code']
        if not isinstance(code,str)or len(code.encode())>250000:raise ValueError('invalid source size')
        if name=='check_lean':return self.compiler.check(code,deadline)
        if name=='submit_proof':
            if self.submitted:raise ValueError('one final submission only')
            dest=self.run/'submission/Task.lean';dest.parent.mkdir();dest.write_text(code)
            self.submitted=True
            return {'submitted':True,'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes()),'independent_verification':'pending'}
        raise ValueError('unknown tool')


class LazyPublicCompiler:
    """Start the single public Lean process only if the model actually checks code."""
    def __init__(self,run,public,lake,name):
        self.args=(run,public,lake,name);self.server=None
        self.count=max([0,*[int(p.name)for p in (run/'checks').glob('*')if p.name.isdigit()]])
    def check(self,code,deadline):
        if self.server is None:self.server=PublicCompiler(*self.args)
        value=self.server.check(code,deadline);self.count=self.server.count
        return value
    def close(self):
        if self.server:self.server.close()


def initial_prompt(run,visible):
    public=run/'model-input/public'
    text='Prove the single main theorem in this public Lean task. Submit the entire Task.lean using submit_proof.\n\n'
    text+='Visible public files:\n'+'\n'.join(sorted(visible))+'\n\n'
    for name in ['PROBLEM.md','Foundation.lean','Task.lean']:
        text+='=== /task/'+name+' ===\n'+(public/name).read_text()+'\n'
    text+='Lean version: leanprover/lean4:v4.33.1. Mathlib revision: 0df444a360eaa60ab8c11dca51a86af692955474.\n'
    return text

