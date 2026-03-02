import asyncio

sleep_lock = asyncio.Lock()

async def worker(n):
    async with sleep_lock:
        await asyncio.sleep(1)
    return n

async def main():
    tasks = [asyncio.create_task(worker(n)) for n in range(10000)]

    try:
        for task in asyncio.as_completed(tasks):
            n = await task
            print(n)
            if n == 2:
                break
    finally:
        for t in tasks:
            if not t.done():
                t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    print("fin")
    

asyncio.run(main())