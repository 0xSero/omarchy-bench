"""Stateful adapter for monitor and window events from the pager socket.

A snapshot is a usual scene. A batch of events is published together so panels
do not see an intermediate frame while a monitor or workspace is moving.
"""

import copy
from topology import solve


class Session:
    def __init__(self, initial):
        self._scene = copy.deepcopy(initial)
        self._frame = solve(initial)
        self.revision = 0

    @property
    def frame(self):
        return copy.deepcopy(self._frame)

    @property
    def scene(self):
        return copy.deepcopy(self._scene)

    def transact(self, events):
        scene = self.scene
        for event in events:
            self._apply(scene, event)
        frame = solve(scene)
        scene["workspaces"] = frame["workspaces"].copy()
        self._scene = scene
        self._frame = frame
        self.revision += 1
        return self.frame

    def _apply(self, s, e):
        op = e["op"]
        if op == "screens":
            s["monitors"] = copy.deepcopy(e["monitors"])
        elif op == "assign":
            if e["monitor"] not in {m["name"] for m in s["monitors"]}:
                raise ValueError("unknown monitor")
            s["workspaces"][e["workspace"]] = e["monitor"]
        elif op == "open":
            w = copy.deepcopy(e["window"])
            if any(row["id"] == w["id"] for row in s["windows"]):
                raise ValueError("already open")
            s["windows"].append(w)
        elif op in ("close", "move", "mode"):
            index = next(
                (i for i, w in enumerate(s["windows"]) if w["id"] == e["id"]), None
            )
            if index is None:
                raise ValueError("unknown window")
            if op == "close":
                s["windows"].pop(index)
            elif op == "move":
                s["windows"][index]["workspace"] = e["workspace"]
            else:
                s["windows"][index]["mode"] = e["mode"]
                if "rect" in e:
                    s["windows"][index]["rect"] = list(e["rect"])
        elif op == "gaps":
            s["inner"] = e["inner"]
            s["outer"] = e["outer"]
        else:
            raise ValueError(f"unknown event {op}")


def replay(lines):
    import json

    state = None
    for line in lines:
        try:
            packet = json.loads(line)
            if "snapshot" in packet:
                state = Session(packet["snapshot"])
            elif state is None:
                raise ValueError("snapshot required")
            else:
                state.transact(packet["events"])
            yield dict(revision=state.revision, frame=state.frame)
        except (ValueError, TypeError, KeyError) as err:
            yield dict(error=str(err), revision=state.revision if state else None)


if __name__ == "__main__":
    import sys, json

    for response in replay(sys.stdin):
        print(json.dumps(response), flush=True)
