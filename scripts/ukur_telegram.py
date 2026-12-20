"""Ukur latensi end-to-end bot lewat akun user (Telethon). Hasil dalam detik."""
import asyncio
import os
import statistics
import time

from telethon import TelegramClient, events

API_ID = int(os.environ["TG_API_ID"])
API_HASH = os.environ["TG_API_HASH"]
BOT = os.environ["BOT_USERNAME"]  # tanpa @
N = 10


async def satu_putaran(client, conv):
    # S1: catat langsung
    t0 = time.perf_counter()
    await conv.send_message("nasi padang 18k")
    await conv.get_response()
    s1 = time.perf_counter() - t0

    # S2: tombol muncul
    t0 = time.perf_counter()
    await conv.send_message("es teh 2 gelas 10k")
    resp = await conv.get_response()
    s2 = time.perf_counter() - t0
    assert resp.buttons, "tombol tidak muncul"

    # S3: klik Ya, pesan diedit jadi "Tercatat"
    diedit = asyncio.Event()

    async def saat_diedit(event):
        if event.message.id == resp.id:
            diedit.set()

    client.add_event_handler(saat_diedit, events.MessageEdited(chats=BOT))
    try:
        t0 = time.perf_counter()
        await resp.click(text="Ya")
        try:
            await asyncio.wait_for(diedit.wait(), timeout=15)
        except asyncio.TimeoutError:
            akhir = await client.get_messages(BOT, ids=resp.id)
            print("TIMEOUT S3. Isi pesan sekarang:", repr(akhir.text))
            raise
        s3 = time.perf_counter() - t0
    finally:
        client.remove_event_handler(saat_diedit)
    return s1, s2, s3


async def main():
    async with TelegramClient("ukur", API_ID, API_HASH) as client:
        async with client.conversation(BOT, timeout=15) as conv:
            await satu_putaran(client, conv)  # sampel buangan (warm-up)
            hasil = []
            for i in range(N):
                hasil.append(await satu_putaran(client, conv))
                print(f"{i + 1:>2}: " + "  ".join(f"{x:.2f}" for x in hasil[-1]))
                await asyncio.sleep(1)
    for nama, kolom in zip(("S1", "S2", "S3"), zip(*hasil)):
        lulus = sum(x < 3 for x in kolom)
        print(
            f"{nama}: rata2 {statistics.mean(kolom):.2f}  "
            f"maks {max(kolom):.2f}  lulus {lulus}/{N}"
        )


asyncio.run(main())