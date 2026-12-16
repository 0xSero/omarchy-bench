import asyncio, sys
from pathlib import Path
from broker import Broker
from journal import Journal
from protocol import decode, message, error, encode


async def serve(socket, state, capacity):
    broker = Broker(Journal(state, capacity))

    async def handle(reader, writer):
        try:
            while raw := await reader.readline():
                i = None
                try:
                    i, method, params = decode(raw)
                    if method == "subscribe":
                        await broker.subscribe(writer, i, reader)
                        return
                    reply = message(i, broker.request(method, params))
                except KeyError:
                    reply = error(i, -32601, "method not found")
                except (ValueError, TypeError):
                    reply = error(i, -32602, "invalid request")
                writer.write(encode(reply))
                await writer.drain()
        except (ConnectionError, BrokenPipeError):
            pass
        finally:
            writer.close()

    Path(socket).unlink(missing_ok=True)
    async with await asyncio.start_unix_server(handle, path=socket) as srv:
        await srv.serve_forever()


if __name__ == "__main__":
    asyncio.run(serve(sys.argv[1], sys.argv[2], int(sys.argv[3])))
