// Route upstream's test collector through the normal omarchy-shell boundary.
// A correct reporter need only implement the public setup(context) interface.
import processes from 'node:child_process'
import { syncBuiltinESMExports } from 'node:module'
import { EventEmitter } from 'node:events'
import plugin from './hooks/opencode-tui.js'

let deliver
for (const name of ['spawn', 'spawnSync']) {
    const original = processes[name]
    processes[name] = function (command, args, ...rest) {
        if (command !== 'omarchy-shell' || !deliver) return original.call(this, command, args, ...rest)
        deliver(args[2], args[3], String(args[4]).split(',').map(Number))
        return Object.assign(new EventEmitter(), { unref() {}, status: 0 })
    }
}
syncBuiltinESMExports()
const setup = plugin.setup
plugin.setup = function(context, testing = {}) {
    deliver = testing.send
    return setup.call(this, context)
}
