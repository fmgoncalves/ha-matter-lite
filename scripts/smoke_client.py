"""Connect to a running server as Home Assistant would, and print its fabric id."""
import asyncio
import sys

import aiohttp
from matter_server.client import MatterClient


async def main():
    async with aiohttp.ClientSession() as session:
        client = MatterClient(sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:5580/ws", session)
        await client.connect()  # raises if the protocol versions are incompatible
        ready = asyncio.Event()
        listener = asyncio.create_task(client.start_listening(ready))
        await asyncio.wait_for(ready.wait(), 20)
        client.get_nodes()
        print(client.server_info.compressed_fabric_id)
        listener.cancel()
        await client.disconnect()


asyncio.run(main())
