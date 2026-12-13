"""Run one isolated mini-SWE-agent 2.4.6 trajectory for each original HARD-51 task."""
import os
os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP="True", MSWEA_SILENT_STARTUP="1",
                  HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
import logging
logging.disable(logging.CRITICAL)
import sys
import re
import hashlib
import secrets
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess as sp
import signal
import time
import urllib.request
from importlib.metadata import version
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0,str(Path(__file__).resolve().parent))
import prepare as prep
from prepare import require, save, sha, HERE, IDS, RUN, OUT, V2, MANIFEST
import grading

ENDPOINT="http://127.0.0.1:8897"
ALIAS="Inkling-2-Mini-Derisked"
VARIANT="Derisked" if prep.MAX else "HarnessHub"
ENGINE="dunno102" if prep.MAX else "dunno100"
EFFORT="max" if prep.MAX else "medium"
MAX_TOKENS=65536 if prep.MAX else 32768
CMD_LIMIT=300 if prep.MAX else 60
LIMITS=["--rm","--pull=never","--network=none","--cpus=1","--memory=4g",
        "--pids-limit=1024","--security-opt=no-new-privileges","--stop-timeout=2",
        "--label","inkling.hard51.agent="+VARIANT,"--entrypoint=/usr/bin/env"]

def completion(messages, tool, attempt_id):
    body=dict(model=ALIAS,messages=messages,tools=[tool],seed=113,temperature=1.0,
              reasoning_effort=EFFORT,parallel_tool_calls=True,max_tokens=MAX_TOKENS)
    headers={"Content-Type":"application/json"}
    if prep.MAX:
        headers["X-Dunno-Attempt-Id"]=attempt_id
    return json.dumps(body).encode(),headers

def local_key():
    path=Path(os.environ["HARD51_KEY_FILE"])
    require(path.is_absolute() and path.is_file() and not path.is_symlink() and
            path.stat().st_uid==os.getuid() and path.stat().st_mode & 0o077==0,
            "Expected an absolute owner-only bearer file")
    key=path.read_text().strip()
    require(16<=len(key)<=4096 and key.isascii() and all(32<ord(c)<127 for c in key),
            "Expected one private token")
    return key

class TaskExpired(BaseException):
    pass

def stop(*unused):
    raise TaskExpired()

class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')

def single(i, dry=False):
    import litellm
    import yaml
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.environments.docker import DockerEnvironment
    from minisweagent.models.litellm_model import LitellmModel, BASH_TOOL
    require(version("mini-swe-agent")=="2.4.6","Agent version")
    task=IDS[i-1]
    image=prep.wait_image(i)
    attempt_id=secrets.token_hex(8)
    dest=RUN/"attempts"/f"{i:02}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),LocalOnly())
    if not dry:
        require((OUT/"controls"/f"{i:02}.json").is_file(), "Run controls first")
        with opener.open(ENDPOINT+"/health",timeout=10) as r:
            health=json.load(r)
        require(health.get("status")=="ok" and health.get("proxy_minimal_mode") is True,"DUNNO Minimal")
        if prep.MAX:
            require(health.get("release")=="1.0.2" and health.get("context_compact_token_limit")==210000
                    and health.get("compact_structured") is True and not health.get("compact_delete_only"),
                    "Expected the dedicated DUNNO 1.0.2 Max server")
        token=local_key()
    config=yaml.safe_load(prep.CONFIG.read_text())
    prompt=(V2/"tasks"/task/"instruction.md").read_text()
    spec=config['agent']
    require(spec['step_limit']==0 and spec['cost_limit']==0,"Step caps")
    spec.update(wall_time_limit_seconds=2940)
    if prep.MAX:
        import hygiene
        require(config["model"]["model_kwargs"]["reasoning_effort"]=="max", "Published effort")
    config['model'].update(model_name="openai/"+ALIAS,model_kwargs={},cost_tracking="ignore_errors")
    class Model(LitellmModel):
        abort_exceptions=[Exception]
        sent=done=generated=0

        def _query(self,messages,**kwargs):
            if dry:
                call=dict(id="offline", type="function", function=dict(name="bash",
                    arguments=json.dumps(dict(command="echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"))))
                msg=dict(role="assistant",content="",tool_calls=[call])
                return litellm.ModelResponse(choices=[dict(message=msg,finish_reason="tool_calls")])
            raw,headers=completion(messages,BASH_TOOL,attempt_id)
            require(token.encode() not in raw,"Local credential")
            headers["Authorization"]="Bearer "+token
            req=urllib.request.Request(ENDPOINT+"/v1/chat/completions",data=raw,
                headers=headers)
            self.sent+=1
            if self.sent==1:
                save(dest/"started.json",dict(task=task,index=i,started=now(),runner_hash=sha(Path(__file__))))
            t=time.monotonic()
            with opener.open(req,timeout=600) as response:
                data=json.load(response)
            self.done+=1
            require("choices" in data and len(data["choices"])==1,"Unexpected completion")
            usage=data['usage']
            self.generated+=int(usage['completion_tokens'])
            log=dict(request=self.done,at=now(),input_tokens=usage['prompt_tokens'],
                     output_tokens=usage['completion_tokens'],seconds=round(time.monotonic()-t,3),
                     request_sha256=hashlib.sha256(raw).hexdigest(),
                     response_sha256=hashlib.sha256(json.dumps(data).encode()).hexdigest())
            if prep.MAX:
                log.update(attempt_id=attempt_id,finish=data["choices"][0].get("finish_reason"))
            with (dest/"usage.jsonl").open("a") as f:
                f.write(json.dumps(log)+"\n")
            return litellm.ModelResponse(**data)

        def _calculate_cost(self,response):
            return dict(cost=0)

    class MediumEnvironment(DockerEnvironment):
        tools=errors=0
        def execute(self,action,**kw):
            self.tools+=1
            r=super().execute(action,**kw)
            self.errors+=int(r.get("returncode")!=0)
            return r

    Base=hygiene.make_environment(DockerEnvironment,2940) if prep.MAX else MediumEnvironment
    class Environment(Base):
        def get_template_vars(self,**kwargs):
            result=super().get_template_vars(**kwargs)
            if prep.MAX:
                result.update(self.uname_info)
            return result
        def cleanup(self):
            cid=getattr(self,'container_id',None)
            if cid:
                require(re.fullmatch(r'[0-9a-f]{64}',cid),"Docker id")
                sp.run(["docker","rm","-f",cid],capture_output=True,timeout=60,check=True)
                self.container_id=None

    ticket=secrets.token_hex(16)
    model=Model(**config["model"])
    sandbox=Environment(image=image,cwd="/app",run_args=LIMITS+["--label","hard51.ticket="+ticket],container_timeout="3h",forward_env=[],
                     timeout=CMD_LIMIT+4,interpreter=["timeout","-k","2",str(CMD_LIMIT),"bash","-lc"],
                     env=config['environment']['env'])
    try:
        cid=sandbox.container_id
        require(re.fullmatch(r'[0-9a-f]{64}',cid), "Docker id")
        fmt="{{.Config.Image}}|{{.HostConfig.NetworkMode}}|{{.HostConfig.Privileged}}|{{len .Mounts}}"
        require(sp.check_output(["docker","inspect","--format",fmt,cid],text=True).strip()==
                image+"|none|false|0","Docker agent isolation")
        sp.run(["docker","exec",cid,"bash","-lc","[ ! -e /tests ] && [ ! -e /solution ] && "
                "command -v timeout && git rev-parse --is-inside-work-tree"],capture_output=True,check=True)
        if prep.MAX:
            uname=sp.check_output(["docker","exec",cid,"bash","-c","uname -s && uname -n && uname -r && uname -v && uname -m"],
                                  text=True,timeout=30).splitlines()
            require(len(uname)==5 and uname[0]=="Linux","Unexpected sandbox uname")
            sandbox.uname_info=dict(zip(("system","node","release","version","machine"),uname))
        if not dry:
            dest.mkdir(parents=True,exist_ok=False)
        start=now()
        t=time.monotonic()
        agent=DefaultAgent(model,sandbox,**spec)
        signal.signal(signal.SIGALRM,stop)
        signal.alarm(3000)
        try:
            result=agent.run(task=prompt)
            status=result["exit_status"]
        except TaskExpired:
            status="Timeout"
        except Exception as exc:
            status="Error_"+type(exc).__name__
        finally:
            signal.alarm(0)
        elapsed=round(time.monotonic()-t,3)
        if prep.MAX:
            sandbox.cancel()
        capture=hygiene.capture_command() if prep.MAX else "git add -A && git diff --cached"
        capture_args=["docker","exec","-w","/app",cid,"bash","-c",capture]
        if dry:
            require(status=="Submitted" and sandbox.tools==1,"Offline test "+status)
            if prep.MAX:
                sample=sp.run(capture_args,timeout=120,capture_output=True)
                require(sample.returncode==0 and not sample.stdout and b"git add -A failed" not in sample.stderr,
                        "Offline capture")
            print("Offline mini-SWE-agent smoke test passed")
            return
        patch=dest/"model.patch"
        with patch.open("xb") as f:
            p=sp.run(capture_args,timeout=120,stdout=f,stderr=sp.PIPE)
        require(p.returncode==0 and b"git add -A failed" not in p.stderr,"Patch capture")
        if not prep.MAX:
            sp.run(["docker","exec","-w","/app",cid,"git","reset","-q"],timeout=60,check=True,capture_output=True)
        info=dict(task=task,index=i,engine=ENGINE,variant=VARIANT,effort=EFFORT,seed=113,
                  temp=1,timeout=3000,command_timeout=CMD_LIMIT,max_tokens=MAX_TOKENS,
                  agent="mini-swe-agent 2.4.6",image_digest=MANIFEST[task]["digest"],
                  started=start,elapsed=elapsed,status=status,tools=sandbox.tools,tool_errors=sandbox.errors,
                  requests=model.sent,responses=model.done,output_tokens=model.generated,
                  patch_sha256=sha(patch),patch_bytes=patch.stat().st_size,
                  usage_sha256=sha(dest/"usage.jsonl") if model.done else None,
                  prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                  protocol_sha256=sha(prep.PROTOCOL),config_sha256=sha(prep.CONFIG),runner_sha256=sha(Path(__file__)))
        if prep.MAX:
            info.update(attempt_id=attempt_id,host_patch_sha256=hygiene.PATCH_SHA256,hygiene_sha256=sha(HERE/"hygiene.py"),
                        pipelines=sandbox.pipelines,pipeline_failures=sandbox.pipeline_failures,stall_warnings=sandbox.warnings)
        save(dest/"attempt.json",info)
        print(f"Captured {i:02} {status} {elapsed:.1f}s {model.done} calls {model.generated} tokens {info['patch_bytes']} bytes",flush=True)
        require(model.done>0,"No model response")
        # Transfer ownership to the parent orchestrator for asynchronous grading.
        save(dest/"sandbox.json",{"cid":cid,"ticket":ticket})
        sandbox.container_id=None
    finally:
        sandbox.cleanup()

def assess(i):
    task=IDS[i-1]
    folder=RUN/"attempts"/f"{i:02}"
    info=json.loads((folder/"attempt.json").read_text())
    require(info['task']==task and info['patch_sha256']==sha(folder/"model.patch"),"Captured diff")
    require(info["responses"]>0,"No generation")
    owner=json.loads((folder/"sandbox.json").read_text())
    cid=owner["cid"]
    require(re.fullmatch("[0-9a-f]{64}",cid),"Container ID")
    live=folder/"live"/"grade.json"
    if live.exists():
        a=json.loads(live.read_text())
    else:
        label='{{index .Config.Labels "hard51.ticket"}}'
        require(sp.check_output(["docker","inspect","--type","container","--format",label,cid],
                                text=True).strip()==owner["ticket"],"Unexpected agent container")
        try:
            a=grading.grade(task,"live",live.parent,live=cid)
        finally:
            sp.run(["docker","rm","-f",cid],timeout=60,capture_output=True,check=True)
    replay=folder/"replay"/"grade.json"
    b=json.loads(replay.read_text()) if replay.exists() else grading.grade(task,"replay",replay.parent,
                                                                          patch=folder/"model.patch")
    require(a["task"]==b["task"]==task and b["patch_sha256"]==info["patch_sha256"],"Replay identity")
    info.update(live=a,replay=b,grader_sha256=sha(HERE/"grading.py"))
    save(OUT/"tasks"/f"{i:02}.json",info)
    print(f"Grade {i:02} live={a['reward']} fresh={b['reward']} {b['grade']} {b['required_passed']}/{b['required']}",flush=True)

def run(start,end):
    import threading
    gate=threading.Event()
    pending=[]
    def generation(i):
        if gate.is_set():
            return
        try:
            folder=RUN/"attempts"/f"{i:02}"
            if not (folder/"attempt.json").is_file():
                require(not folder.exists(),"Review interrupted task "+str(i))
                print(f"Starting {i:02} {IDS[i-1].split('__')[1][:17]}",flush=True)
                sp.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"one",str(i)],check=True)
            data=json.loads((folder/"attempt.json").read_text())
            pending.append(grader.submit(assess,i))
            require(not data['status'].startswith('Error_'),"Check agent error "+str(i))
        except BaseException:
            gate.set()
            raise
    with ThreadPoolExecutor(max_workers=1) as grader:
        with ThreadPoolExecutor(max_workers=2) as agents:
            jobs=[agents.submit(generation,i) for i in range(start,end+1)
                  if not (OUT/"tasks"/f"{i:02}.json").exists()]
            for f in as_completed(jobs):
                f.result()
        for f in pending:
            f.result()

def self_test():
    # No key, model, agent installation, Linux or Docker required.
    raw,headers=completion([],{"type":"function"},"0011223344556677")
    request=json.loads(raw)
    if prep.MAX:
        settings=json.loads((HERE/"max-1.0.2/profile.json").read_bytes())["settings"]
        require(headers.get("X-Dunno-Attempt-Id")=="0011223344556677", "Attempt isolation")
    else:
        settings={"effort":"medium","max_tokens":32768,"variant":"HarnessHub","command_timeout":60,
                  "seed":113,"temperature":1}
        require("X-Dunno-Attempt-Id" not in headers,"Original headers")
    require(request["reasoning_effort"]==settings["effort"] and request["max_tokens"]==settings["max_tokens"]
            and request["temperature"]==settings["temperature"] and request["seed"]==settings["seed"]
            and CMD_LIMIT==settings["command_timeout"] and VARIANT==settings["variant"]
            and request["parallel_tool_calls"] is True and "Authorization" not in headers,
            "Request profile")
    require(sha(prep.PROTOCOL)==prep.PROTOCOL_SHA, "Original protocol")
    print(f"Runner | {VARIANT}, {EFFORT}, {MAX_TOKENS} output tokens, {CMD_LIMIT}s per shell command")

if __name__=="__main__":
    os.umask(0o077)
    if sys.argv[1:]==["self-test"]:
        self_test()
    elif sys.argv[1:]==["smoke"]:
        prep.validate()
        single(1,True)
    elif sys.argv[1:2]==["one"]:
        i=int(sys.argv[2])
        require(1<=i<=51,"Range")
        prep.validate()
        single(i)
    else:
        prep.validate()
        a,b=map(int,sys.argv[1:])
        require(1<=a<=b<=51,"Range")
        for i in range(a,b+1):
            require((OUT/"controls"/f"{i:02}.json").is_file(), "Run both controls before sampling")
        run(a,b)
