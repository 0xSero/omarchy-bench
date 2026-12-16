import asyncio
from protocol import encode, notification, message


class Broker:
    def __init__(self, journal):
        self.journal = journal
        self.listeners = {}

    def request(self, method, params):
        if method == "groups":
            return self.journal.groups()
        if method == "dnd":
            if type(params.get("enabled")) is not bool:
                raise ValueError("expected boolean")
            self.journal.dnd = params["enabled"]
            self.journal.save()
            return True
        if method != "notify":
            raise KeyError(method)
        record = notification(**params)
        if self.journal.dnd and self.journal.groups().get(record["app"]) is None:
            return None
        record = self.journal.append(record)
        packet = encode({"jsonrpc": "2.0", "method": "event", "params": record})
        self.broadcast(packet)
        return record["id"]

    def broadcast(self, packet):
        # A listener's mailbox retains the most recent desktop state.
        for queue in self.listeners.values():
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(packet)

    async def subscribe(self, writer, i, reader):
        queue = asyncio.Queue(1)
        self.listeners[writer] = queue
        writer.write(encode(message(i, True)))
        try:
            while not writer.is_closing() and not reader.at_eof():
                try:
                    packet = await asyncio.wait_for(queue.get(), 1)
                except TimeoutError:
                    continue
                writer.write(packet)
                await writer.drain()
        finally:
            self.listeners.pop(writer, None)
