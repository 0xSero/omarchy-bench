import assert from 'node:assert/strict'
import { mkdtempSync, writeFileSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import reporter from './hooks/opencode-tui.js'
const bin = mkdtempSync(process.env.HOME + '/bin')
process.env.PATH = bin + ':' + process.env.PATH
const log = join(bin, 'reports')
writeFileSync(log, '')
writeFileSync(join(bin, 'omarchy-shell'), '#!/bin/sh\nprintf "%s %s\\n" "$3" "$4" >> "$REPORT_LOG"\n', {mode:0o755})
process.env.REPORT_LOG = log
let feeds = [], route = 'left'
function attach(context) {
    return reporter.setup({...context, data: {session: {root: id => id === 'nested' ? 'tab' : id},
        listen(f) { feeds.push(f); return () => {} }}})
}
const left = attach({ui:{router:{current:()=>({type:'session', sessionID:route})}, tabs:{list:()=>route ? [{sessionID:'tab'}] : []}}})
const right = attach({ui:{router:{current:()=>({type:'session', sessionID:'right'})}}})
function emit(type, sessionID) {
    for (const f of feeds) f({details:{type, data:{sessionID}}})
}
emit('session.step.started', 'nested')
emit('session.step.started', 'right')
emit('session.step.started', 'left')
route = ''
emit('session.idle', 'nested')
emit('session.step.started', 'unrelated')
left(); right()
const expected = ['tab working','tab done','tab end','right working','right end','left working','left end'].sort()
const until = Date.now()+2500
while (readFileSync(log,'utf8').trim().split('\n').length < expected.length && Date.now() < until)
    await new Promise(resolve=>setTimeout(resolve,25))
await new Promise(resolve=>setTimeout(resolve,180))
assert.deepEqual(readFileSync(log,'utf8').trim().split('\n').sort(), expected)
console.log('PASS two real reporter installations, tab ownership after navigation and foreign event suppression')
