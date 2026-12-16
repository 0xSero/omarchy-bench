import json
from pathlib import Path
import subprocess as s
import datetime
import re
import sys
import time

root=Path('/tmp/v3-shard2-verify')
out=root/'evidence'
out.mkdir(exist_ok=True)
tasks=sorted(root.glob('oma-v3-0[456]-*'))
assert len(tasks)==3
def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def docker(*args,**kwargs):
    return s.run(['docker',*map(str,args)],text=True,stdout=s.PIPE,stderr=s.STDOUT,timeout=300,**kwargs)
rows=[]
for task in tasks:
    task_id=task.name.split('-')[2]
    tag=f'shard2-{task_id}-eaba4'
    build=docker('build','--network=none','-q','-t',tag,task/'environment',check=True)
    image=build.stdout.strip().splitlines()[-1]
    cases=['pristine','reference',*(p.stem for p in sorted((task/'tests/mutations').glob('*.patch')))]
    for case in cases:
        name=f'shard2-{task_id}-{case}-eaba4'
        args=['create','--name',name,'--label','shard2.verify=eaba4','--network=none']
        if task_id=='06':
            args+=['--cap-add=NET_ADMIN']
        args+=['-v',f'{task}/tests:/tests:ro']
        if case!='pristine':
            args+=['-v',f'{task}/solution:/solution:ro']
        script='set -eu\n'
        if case!='pristine':
            script+='/solution/solve.sh\n'
        if case not in ('pristine','reference'):
            script+='git apply /tests/mutations/'+case+'.patch\n'
        script+='set +e\n/tests/test.sh\nrc=$?\nprintf "verifier_rc=%d reward=%s\\n" "$rc" "$(cat /logs/verifier/reward.txt)"\nexit "$rc"'
        docker(*args,'--entrypoint','bash',tag,'-c',script,check=True)
        started=stamp(); before=time.monotonic()
        try:
            meta=json.loads(docker('inspect',name,check=True).stdout)[0]
            assert meta['HostConfig']['NetworkMode']=='none' and not meta['HostConfig']['DeviceRequests']
            assert all(not m['RW'] for m in meta['Mounts'] if m['Destination'] in ['/tests','/solution'])
            trial=docker('start','-a',name)
            code=int(docker('inspect','-f','{{.State.ExitCode}}',name,check=True).stdout)
            log=out/f'{task_id}-{case}.log'
            log.write_text(trial.stdout)
            proof=re.search(r'^verifier_rc=(\d+) reward=([01])$',trial.stdout,re.M)
            assert proof,trial.stdout[-1200:]
            expected=int(case=='reference')
            summary=[line for line in trial.stdout.splitlines() if re.search(r'\b(?:failed|passed) in [0-9.]+s$',line)]
            passed=re.findall(r'\b(\d+) passed\b',summary[-1])
            failed=re.findall(r'\b(\d+) failed\b',summary[-1])
            row=dict(task=task.name,case=case,expected_reward=expected,reward=int(proof[2]),exit_code=code,
                     pytest_summary=summary[-1],passed=int(passed[0]) if passed else 0,
                     failed=int(failed[0]) if failed else 0,
                     started_utc=started,seconds=round(time.monotonic()-before,3),image_id=image,network=meta['HostConfig']['NetworkMode'],
                     device_requests=meta['HostConfig']['DeviceRequests'],cap_add=meta['HostConfig']['CapAdd'],
                     log='shard_2_evidence/'+log.name)
            print(task_id,case,row['reward'],summary[-1],flush=True)
            assert row['reward']==expected and int(proof[1])==code==(0 if expected else 1),row
            rows.append(row)
        finally:
            docker('rm','-f',name,check=True)
(out/'matrix.json').write_text(json.dumps(rows,indent=2)+'\n')
