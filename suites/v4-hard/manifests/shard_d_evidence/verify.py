"""Run from the shard staging directory. Select phases with build, matrix or clean."""
import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys

root = Path.cwd()
evidence = root / 'manifests/shard_d_evidence'
logs = evidence / 'logs'
logs.mkdir(parents=True, exist_ok=True)
tasks = sorted((root / 'tasks').glob('oma-v4-d*'))
modes = ['pristine', 'oracle', 'partial1', 'partial2', 'partial3']


def docker(args, seconds):
    return subprocess.run(['timeout', '-k', '5', str(seconds), 'docker', *map(str, args)],
                          capture_output=True, text=True, timeout=seconds + 12)


def record(result, path):
    path.write_text(result.stdout + result.stderr)
    return result.returncode


def build(task):
    return record(docker(['build', '--network=none', '--pull=false', '-t', task.name,
                          task / 'environment'], 210), logs / (task.name + '-build.log'))


def trial(job):
    task, mode, repeat = job
    name = f'{task.name}-{mode}-{repeat}'
    args = ['run', '--name', name, '--rm', '--runtime', 'runc', '--network=none', '--cpus=1',
            '--memory=1g', '--pids-limit=180', '-e', 'NVIDIA_VISIBLE_DEVICES=void',
            '-v', f'{task}/tests:/tests:ro']
    edit = task / 'solution/solve.sh' if mode == 'oracle' else evidence / 'mutations' / task.name / (mode + '.sh')
    if mode != 'pristine':
        args += ['-v', f'{edit}:/repair:ro']
    command = '''set -eu
test "$(ls /sys/class/net)" = lo
test ! -S /var/run/docker.sock
test ! -e /dev/dri && test ! -e /dev/nvidiactl
findmnt -rn -o OPTIONS /tests | tr , '\\n' | grep -qx ro
if test -f /repair; then runuser -u omarchy -- bash /repair; fi
echo 'RUN_VERIFIER'
status=0
bash /tests/test.sh || status=$?
reward=$(cat /logs/verifier/reward.txt)
echo "RESULT exit=$status reward=$reward"
'''
    try:
        result = docker([*args, task.name, 'bash', '-c', command], 230)
        record(result, logs / (name + '.log'))
        lines = result.stdout.splitlines()
        marker = next((x for x in lines if x.startswith('RESULT exit=')), '')
        return dict(task=task.name, mode=mode, repeat=repeat, docker_exit=result.returncode,
                    result=marker, accepted=result.returncode == 0 and
                    marker == ('RESULT exit=0 reward=1' if mode == 'oracle' else 'RESULT exit=1 reward=0'))
    finally:
        docker(['rm', '-f', name], 12)


def main():
    phase = sys.argv[1]
    selected = [task for task in tasks if not sys.argv[2:] or task.name[7:10] in sys.argv[2:]]
    if not selected:
        raise SystemExit('No matching task')
    if phase == 'build':
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            result = dict(zip([t.name for t in selected], pool.map(build, selected)))
        print(json.dumps(result)); return int(any(result.values()))
    if phase in ('matrix', 'probe'):
        jobs = [(t, m, n) for t in selected for m in (modes if phase == 'matrix' else ['oracle'])
                for n in (range(1, 3) if phase == 'matrix' else [0])]
        rows = []
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for row in pool.map(trial, jobs):
                print(json.dumps(row), flush=True)
                rows.append(row)
        suffix = '-' + '-'.join(sys.argv[2:]) if sys.argv[2:] else ''
        (evidence / (phase + suffix + '.json')).write_text(json.dumps(rows, indent=2) + '\n')
        return int(not all(r['accepted'] for r in rows))
    if phase == 'clean':
        removed = {}
        for t in selected:
            result = docker(['image', 'rm', t.name], 35)
            removed[t.name] = {'exit': result.returncode, 'output': result.stdout + result.stderr}
        check = [docker(['ps', '-a', '--filter', 'name=^/oma-v4-d', '--format', '{{.Names}}'], 12),
                 docker(['images', '--format', '{{.Repository}}:{{.Tag}}', 'oma-v4-d*'], 12)]
        report = {'containers': check[0].stdout.splitlines(), 'images': check[1].stdout.splitlines(),
                  'exit_codes': [x.returncode for x in check], 'image_removals': removed}
        (evidence / 'cleanup.json').write_text(json.dumps(report, indent=2) + '\n')
        return int(any(x['exit'] for x in removed.values()) or any(x.returncode or x.stdout.strip() for x in check))
    raise SystemExit('Unknown phase')


if __name__ == '__main__':
    sys.exit(main())
