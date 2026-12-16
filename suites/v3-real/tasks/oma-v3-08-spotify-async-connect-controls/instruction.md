# Repair Spotify Connect playback feedback

When I press play just after opening Spotify, the plugin tells me to approve playback even while it is still checking my local credentials. I need to know when to try again and when I actually need to approve this computer. Old play requests should clear after either message. Keep external speaker controls working during activation and while the helper is busy. Rapid volume changes should settle on my latest choice, repeated skips should each happen, and cancelling a device should discard its outstanding commands. Switching between speakers with the same display name also restores the wrong volume after mute. Each speaker should get its own previous level back, including a quiet setting. The browser sign-in callback should finish cleanly even when its HTTP reply arrives in pieces or either side disconnects.

The plugin checkout is at `/home/omarchy/omarchy-spotify`. Keep the packaged Omarchy installation intact.
