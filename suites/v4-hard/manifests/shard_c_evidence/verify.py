"""Run from the shard staging directory with tasks/ and manifests/shard_c_evidence/."""
import argparse
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import uuid

root = Path.cwd()
evidence = root / "manifests/shard_c_evidence"


def docker(*args, timeout=30, check=True):
    return subprocess.run(["docker", *map(str,args)], cwd=root, text=True, errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, check=check)


def run_case(item):
    task, mode, mutation, repeat = item
    suffix = f"{mode}-{repeat}"
    name = f"{task.name}-{suffix}-{uuid.uuid4().hex[:8]}"
    args = ["create","--pull=never","--name",name,"--network=none","--cpus=1","--memory=2g",
            "-v",f"{task}/tests:/tests:ro","--entrypoint","bash"]
    setup = ""
    if mode == "oracle":
        args += ["-v",f"{task}/solution:/solution:ro"]
        setup = "runuser -u omarchy -- bash /solution/solve.sh\n"
    if mutation:
        args += ["-v", f"{mutation}:/mutation.patch:ro"]
        setup = "runuser -u omarchy -- git apply --whitespace=nowarn /mutation.patch\n"
    args += [task.name+":shardc","-c","set -eu\n"+setup+"""
runuser -u omarchy -- test -w .
echo SETUP_OK
test ! -e /var/run/docker.sock
test ! -e /dev/nvidiactl
set +e
bash /tests/test.sh
v=$?
echo "VERIFIER_EXIT=$v REWARD=$(cat /logs/verifier/reward.txt)"
exit "$v"
"""]
    cid = docker(*args).stdout.strip()
    try:
        inspection = json.loads(docker("inspect",cid).stdout)[0]
        network = inspection["HostConfig"]["NetworkMode"]
        devices = inspection["HostConfig"].get("DeviceRequests")
        mounts = inspection["Mounts"]
        assert network=="none" and not devices and not inspection["HostConfig"]["Privileged"]
        assert all(not m["RW"] for m in mounts if m["Destination"] in ("/tests","/solution","/mutation.patch"))
        assert not any(m["Destination"].endswith("docker.sock") for m in mounts)
        start = datetime.datetime.now(datetime.timezone.utc).isoformat()
        proc = docker("start","-a",cid,timeout=450,check=False)
        out = proc.stdout
        info = json.loads(docker("inspect",cid).stdout)[0]
        code = info["State"]["ExitCode"]
        reward = next((r for r in (0,1) if f"VERIFIER_EXIT={code} REWARD={r}" in out),None)
        path = evidence/"logs"/task.name/(suffix+".log")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(out)
        expected = int(mode=="oracle")
        valid = ("SETUP_OK" in out and reward==expected and code==(0 if expected else 1)
                 and not info["State"]["OOMKilled"])
        row = dict(task=task.name,case=mode,repeat=repeat,started_utc=start,expected_reward=expected,
                   reward=reward,exit_code=code,passed=valid,network=network,device_requests=devices,
                   privileged=False,tests_read_only=True,cpu_limit=1,memory_mb=2048,image_id=info["Image"],
                   log=str(path.relative_to(evidence.parent)),log_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        print(task.name,suffix,reward,code,valid,flush=True)
        return row
    finally:
        docker("rm","-f",cid)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only",nargs="*")
    parser.add_argument("--build",action="store_true")
    parser.add_argument("--cleanup",action="store_true")
    opts = parser.parse_args()
    tasks = sorted(root.glob("tasks/oma-v4-c[0-9][0-9]-*"))
    if opts.only:
        tasks=[t for t in tasks if t.name.split("-")[2] in opts.only]
    assert tasks
    jobs=[]
    for task in tasks:
        image=task.name+":shardc"
        if opts.cleanup:
            docker("image","rm",image)
            continue
        if opts.build:
            out=docker("build","--network=none","--pull=false","-t",image,task/"environment",timeout=450)
            (evidence/"builds").mkdir(exist_ok=True)
            (evidence/"builds"/(task.name+".log")).write_text(out.stdout)
        mutations=sorted((evidence/"mutations"/task.name).glob("*.patch"))
        assert len(mutations)>=3
        for mode,patch in [("pristine",None),("oracle",None)]+[(m.stem,m) for m in mutations]:
            for n in (1,2): jobs.append((task,mode,patch,n))
    if opts.cleanup: return
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(run_case,jobs))
    for task in tasks:
        (evidence/(task.name+".json")).write_text(json.dumps([r for r in rows if r["task"]==task.name],indent=2)+"\n")
    raise SystemExit(int(not all(r["passed"] for r in rows)))


if __name__=="__main__":
    main()
