A launcher action that succeeds silently opens a blank floating terminal on my machine. It happens when the session emits OSC 3008 start/end notices, including when a notice arrives in pieces. I can reproduce it by running a launcher command that writes those notices to its terminal and immediately exits successfully.

The window should stay closed for session notices alone. If I add ordinary output, an interactive prompt, an incomplete escape at exit, or a failing exit status, I still need the normal terminal, its original output, and the real exit status.
