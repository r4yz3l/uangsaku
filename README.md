# UangSaku

Bot Telegram pencatat uang saku untuk mahasiswa rantau. Kirim pengeluaran dalam satu baris teks bebas, dan bot langsung menghitung berapa batas belanjamu hari ini sampai kiriman berikutnya.

Proyek kelompok 4, mata kuliah Pengembangan Produk IT.

## Fitur

- **Catat dengan teks bebas.** Cukup tulis satu baris seperti `nasi padang 18k` atau `kopi ceban`. Parser mengenali `k`, `rb`, `jt`, dan slang nominal seperti `ceban`, `goceng`, `sejuta`, lalu menebak kategorinya.
- **Konfirmasi saat ragu.** Kalau parser tidak yakin, bot menampilkan tombol **Ya** / **Ubah**.
- **Batas belanja harian (Safe-to-Spend).** Dihitung dari `(budget - pengeluaran sejak awal siklus sampai kemarin) // jumlah hari sampai kiriman berikutnya`. Hari ini dihitung, hari kiriman tidak, minimal 1 hari, dan hasilnya boleh negatif.
  Contoh: budget Rp2.000.000, kiriman tanggal 30, hari ini 19 Desember, maka ada 11 hari dan batasnya Rp181.818.
- **Pengingat harian.** Lewat JobQueue, hanya dikirim ke pengguna yang hari itu belum mencatat.
- **Penanganan error.** Kalau terjadi error saat memproses pesan, bot membalas dengan pesan ramah dan mencatat traceback di log.

### Perintah bot

| Perintah | Fungsi |
|---|---|
| `/start` | Atur uang bulanan (minimal Rp100.000) dan tanggal kiriman (1-31) |
| `/sisa` | Lihat batas belanja, yang sudah terpakai, dan sisa hari ini |
| `/bantuan` | Daftar perintah dan contoh input |
| `/batal` | Keluar dari proses pengaturan |

## Teknologi

Python 3.12 (minimal 3.11), python-telegram-bot[job-queue] v20+, SQLite (stdlib), python-dotenv, tzdata. Pengembangan: pytest dan ruff.

## Setup

Butuh Python 3.11 atau lebih baru dan token bot dari [@BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/r4yz3l/uangsaku.git
cd uangsaku
python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash
# source .venv/bin/activate        # Linux / macOS
pip install -e ".[dev]"
cp .env.example .env
```

Buka `.env`, lalu isi `BOT_TOKEN` dengan token dari @BotFather. **Jangan commit file `.env`.**

| Variabel | Wajib | Default | Keterangan |
|---|---|---|---|
| `BOT_TOKEN` | ya | - | Token dari @BotFather |
| `REMINDER_TIME` | tidak | `19:00` | Jam pengingat, format `HH:MM`, zona Asia/Jakarta (WIB) |
| `DB_PATH` | tidak | `uangsaku.db` | Lokasi file database SQLite |

## Menjalankan

```bash
python -m uangsaku.main
```

Bot memakai long polling, jadi tidak perlu server publik. Biarkan proses tetap berjalan agar bot merespons dan pengingat terkirim.

## Menjalankan test

```bash
ruff check . && pytest
```

Perintah yang sama dijalankan oleh CI (GitHub Actions, job `test`) pada setiap Pull Request.

## Struktur repo

```
src/uangsaku/
  core/
    parser.py      # parsing teks bebas -> nominal + kategori
    budget.py      # hitung Safe-to-Spend dan periode kiriman
  bot/
    handlers.py    # handler perintah, alur catat, tombol Ya/Ubah, error handler
    helpers.py     # format rupiah, teks bantuan, tanggal WIB
    reminders.py   # pengingat harian (JobQueue)
  db.py            # penyimpanan SQLite
  main.py          # titik masuk bot
tests/             # pytest
scripts/ukur_telegram.py   # alat uji lokal: ukur latensi bot (butuh telethon, bukan bagian bot)
docs/keterlacakan.md       # pemetaan story -> PR -> test
docs/bukti-pengujian.md    # bukti NFR: latensi, akurasi, Safe-to-Spend
.github/workflows/ci.yml   # ruff check + pytest
```

Pembagian kerja: Rayzel (`bot/*`, `main.py`), Aziz (`core/parser.py`), David (`core/budget.py`, `db.py`).

## Alur kerja Git

1. Buat branch dari `main`, misalnya `feat/...`, `fix/...`, atau `docs/<nama>`.
2. Commit dengan format conventional: `feat:`, `fix:`, `test:`, `docs:`, `chore:`.
3. Sebelum push: `git pull --rebase origin main`.
4. Push, lalu buka Pull Request. Tulis `Closes #N` bila ada issue terkait.
5. Tunggu check `test` hijau dan review. Aturan (ruleset) `main` mewajibkan PR dan check `test`, serta memblokir force push.

Jangan commit `.env`, `.venv`, `*.db`, `*.session`, `__pycache__`, `*.egg-info`.

## Batasan MVP

- Pengingat hanya jalan saat bot menyala; belum ada hosting yang selalu aktif.
- Jam pengingat satu untuk semua pengguna (dari `REMINDER_TIME`), belum bisa diatur per pengguna.
- Belum ada fitur hapus atau ubah catatan.
- Belum ada input tanggal lampau seperti `kemarin ...`.
- Belum ada rekap yang bisa diunduh.
- Hanya bot Telegram; aplikasi Android di luar cakupan.

## Keterlacakan dan bukti pengujian

Hubungan antara user story, Pull Request, dan test ada di [docs/keterlacakan.md](docs/keterlacakan.md). Bukti NFR (latensi, akurasi parser, Safe-to-Spend) ada di [docs/bukti-pengujian.md](docs/bukti-pengujian.md).

## Lisensi

[MIT](LICENSE)
