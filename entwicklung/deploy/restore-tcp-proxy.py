import asyncio, os

async def pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    finally:
        writer.close()

async def handle(reader, writer):
    try:
        upstream_reader, upstream_writer = await asyncio.open_connection(os.environ['RESTORE_IP'], 8123)
        await asyncio.gather(pipe(reader, upstream_writer), pipe(upstream_reader, writer))
    except (OSError, ConnectionError):
        writer.close()

async def main():
    server = await asyncio.start_server(handle, '192.0.2.17', 8124)
    async with server:
        await server.serve_forever()

asyncio.run(main())
