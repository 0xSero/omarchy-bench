import datetime
import json
import os
from pathlib import Path
import subprocess
import time

home = Path.home()
now = int(time.time())
iso = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat()
def history(path, rows):
    file = home / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text('broken line\n' + '\n'.join(map(json.dumps, rows)))

marker = 'abcdefghijklmnopqrstuvwxyz'
history('.claude/history.jsonl', [dict(timestamp=now*1000, sessionId='a', display='Review ghp_'+marker+' for me')])
history('.codex/history.jsonl', [dict(ts=now, session_id='b', text='Save access_token='+marker+' locally')])
for folder, session in [('one', 'g1'), ('two', 'g2')]:
    rows = [dict(timestamp=iso, session_id=session, prompt='check the ordinary notes'),
            dict(timestamp=iso, session_id='g1', prompt='password: '+marker),
            dict(timestamp='invalid', session_id='junk', prompt='discard this row')]
    history('.grok/sessions/'+folder+'/prompt_history.jsonl', rows)
    (home/'.grok/sessions'/folder/'state.json').write_text('{}')
proc = subprocess.run(['bun','collector.ts'], text=True, capture_output=True, check=True, timeout=16)
snap = json.loads(proc.stdout)['ai']
texts = [r['text'] for r in snap['recent']]
assert marker not in proc.stdout and marker not in proc.stderr, 'fixture credential visible'
assert sorted(texts) == sorted(['Review ghp_[redacted] for me','Save access_token=[redacted] locally',
                               'check the ordinary notes','password: [redacted]'] +
                              ['check the ordinary notes','password: [redacted]']), texts
assert snap['providers']['grok']['sessions'] == 2, snap['providers']['grok']
assert snap['counts']['grok']['total'] == 4
assert sum(cell[1].get('grok',0) for cell in snap['heatmap']['cells']) == 4
print('PASS cross-provider cards, session identity across projects, counters and heatmap')
