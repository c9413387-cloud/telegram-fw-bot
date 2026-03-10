from telethon import TelegramClient, errors
from telethon.tl.types import InputMessagesFilterVideo
import asyncio
import os
import time

api_id = 
api_hash = ""

source_channel = 
target_channel = 

progress_file = "last_id.txt"
sent_file = "sent_ids.txt"
count_file = "total_count.txt"

client = TelegramClient("session", api_id, api_hash)

total_videos = 0
count_done = False

async def count_videos():
    global total_videos, count_done
    print("Counting videos in background...")

    # Load saved count if exists
    if os.path.exists(count_file):
        with open(count_file, "r") as f:
            saved = f.read().strip()
            if saved.isdigit():
                total_videos = int(saved)
                print(f"Loaded saved count: {total_videos}")

    # Continue counting only if needed
    counted = total_videos
    async for msg in client.iter_messages(source_channel):
        if msg.media:
            counted += 1
            if counted % 200 == 0:
                print(f"Counted {counted} media so far...")

    total_videos = counted
    count_done = True

    with open(count_file, "w") as f:
        f.write(str(total_videos))

    print(f"Final total media count: {total_videos}")

async def forward_videos():
    global total_videos

    last_id = 0
    sent_ids = set()
    delay = 0.15

    if os.path.exists(progress_file):
        with open(progress_file, "r") as f:
            last_id = int(f.read().strip() or 0)

    if os.path.exists(sent_file):
        with open(sent_file, "r") as f:
            sent_ids = set(map(int, f.read().splitlines()))

    forwarded = len(sent_ids)
    start_time = time.time()

    async for msg in client.iter_messages(source_channel, min_id=last_id):
        try:
            if msg.id in sent_ids:
                continue

            if not msg.media:
                continue

            await client.forward_messages(target_channel, msg)

            with open(progress_file, "w") as f:
                f.write(str(msg.id))

            with open(sent_file, "a") as f:
                f.write(str(msg.id) + "\n")

            sent_ids.add(msg.id)
            forwarded += 1

            elapsed = time.time() - start_time
            speed = forwarded / elapsed if elapsed else 0
            remaining = max(total_videos - forwarded, 0)
            eta = remaining / speed if speed else 0
            percent = (forwarded / total_videos) * 100 if total_videos else 0

            print(
                f"{forwarded}/{total_videos if total_videos else '?'} "
                f"({percent:.2f}%) | Speed {speed:.2f}/s "
                f"| ETA {eta/3600:.2f} hrs | Delay {delay:.2f}s"
            )

            if delay > 0.10:
                delay -= 0.01

            await asyncio.sleep(delay)

        except errors.FloodWaitError as e:
            wait_time = e.seconds + 10
            print(f"FloodWait — sleeping {wait_time}s")
            delay = 0.8
            await asyncio.sleep(wait_time)

        except Exception as e:
            print("Error:", e)
            delay = min(delay + 0.1, 1.5)
            await asyncio.sleep(delay)

async def main():
    await asyncio.gather(
        count_videos(),
        forward_videos()
    )

with client:
    client.loop.run_until_complete(main())
