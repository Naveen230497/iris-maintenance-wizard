import asyncio
import websockets

async def test_ws():
    uri = "ws://127.0.0.1:8000/api/v1/ws/stream"
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to WS!")
            # Wait for 3 messages
            for i in range(3):
                msg = await websocket.recv()
                print("Received:", msg[:100], "...")
    except Exception as e:
        print("Failed to connect or receive:", e)

asyncio.run(test_ws())
