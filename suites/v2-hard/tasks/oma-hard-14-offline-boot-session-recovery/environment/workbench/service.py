from transport import expand
from store import Document, sync_directory
from session import login, consume
from retry import due, progress


def handle(request, state):
    request = expand(request, state)
    doc = Document(state / "session.json")
    with doc.lock():
        if request["op"] == "login":
            result = login(request)
        elif request["op"] == "tick":
            previous = doc.read({})
            if not previous:
                return progress(status="signed-out")
            if not due(previous["retry"], request["now"]):
                return previous["retry"]
            result = consume(
                previous, request["response"], request["now"], request["seed"]
            )
        else:
            raise ValueError("unknown event")
        if result is None:
            doc.path.unlink(missing_ok=True)
            sync_directory(state)
            return progress(status="signed-out")
        doc.write(result)
        return result["retry"]
