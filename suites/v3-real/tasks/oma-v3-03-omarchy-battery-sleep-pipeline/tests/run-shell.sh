#!/bin/bash
set -eu
export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
python3 /tests/upower_bus.py "$XDG_RUNTIME_DIR/bus-ready" &
upower=$!
trap 'kill "$upower" 2>/dev/null || true' EXIT
for ((i=0;i<100;i++)); do
  [[ ! -e $XDG_RUNTIME_DIR/bus-ready ]] || break
  sleep .02
done
[[ -e $XDG_RUNTIME_DIR/bus-ready ]]
if [[ $SCENARIO == panel ]]; then
  # The real popup needs a layer-shell compositor. Use software-only wlroots.
  # Arch's sway has a scheduling file capability. Headless rendering needs none.
  install -m755 /usr/bin/sway "$XDG_RUNTIME_DIR/sway"
  WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 "$XDG_RUNTIME_DIR/sway" -c /tests/sway.conf >"$XDG_RUNTIME_DIR/sway.log" 2>&1 &
  compositor=$!
  trap 'kill "$upower" "$compositor" 2>/dev/null || true' EXIT
  for ((i=0;i<100;i++)); do
    for socket in "$XDG_RUNTIME_DIR"/wayland-*; do
      [[ -S $socket ]] || continue
      export WAYLAND_DISPLAY=${socket##*/} QT_QPA_PLATFORM=wayland
      break 2
    done
    sleep .02
  done
  [[ -n ${WAYLAND_DISPLAY:-} ]] || { cat "$XDG_RUNTIME_DIR/sway.log"; exit 1; }
fi
quickshell --no-color -p "$1"
