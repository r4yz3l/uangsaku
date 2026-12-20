# Keterlacakan: Story -> PR -> Test

Semua PR di bawah berstatus merged ke `main`. Nomor dan isi story mengacu pada dokumen tugas kelompok 4 (User Story & Acceptance Criteria, Pertemuan 4). Nama file test diambil dari riwayat git.

| Story | Kategori | Isi | Issue | PR | Test |
|---|---|---|---|---|---|
| 1 | Must | Catat pengeluaran dengan satu baris teks | #4 (ditutup) | #2 parser nominal; #7 slang nominal; #8 kamus kategori; #9 kasus pinggiran; #10 alur catat dan tombol Ya/Ubah | `tests/test_parser.py`, `tests/test_bot_catat.py` |
| 2 | Must | Atur uang bulanan dan tanggal kiriman | #21 (ditutup) | #1 db settings; #6 `/start`; #30 tolak uang bulanan di bawah Rp100.000 | `tests/test_db.py`, `tests/test_bot_helpers.py`, `tests/test_bot_flow.py` |
| 3 | Must | Lihat batas belanja hari ini setiap kali mencatat | #22 (ditutup) | #3 hitungan Safe-to-Spend; #10 batas tampil setelah mencatat, `/sisa`, `/bantuan`; #15 `/batal` di luar proses dan catatan lewat batas; #16 perbaikan `/sisa` | `tests/test_budget.py`, `tests/test_bot_status.py`, `tests/test_bot_catat.py`, `tests/test_bot_sisa.py` |
| 4 | Should | Batalkan/ubah catatan | #23 (terbuka) | - | - |
| 5 | Should | Catat hari yang terlewat ("kemarin ...") | #24 (terbuka) | - | - |
| 6 | Should | Pengingat harian pada jam pilihan | #25 (terbuka) | Sebagian: pengingat harian dengan jam global (`REMINDER_TIME`) lewat #12, #13, #14; jam per pengguna belum | `tests/test_reminders.py`, `tests/test_db.py` |
| 7 | Could | Rekap pengeluaran yang dapat diunduh | #26 (terbuka) | - | - |
| 8 | Won't | Pencatatan otomatis dari notifikasi bank | #27 (ditutup, tidak dikerjakan) | - | - |

Catatan:
- Issue #11 (query DB untuk pengingat) terkait Story 6 melalui PR #13.
- PR #5 (`chore`: untrack egg-info) tidak terkait story.
- PR #17 (`chore`: .gitignore dan .env.example) tidak terkait story.
- PR #18 (`feat`: error handler global) berlaku lintas semua perintah dan tidak terkait satu story; test: `tests/test_bot_error.py`.
- Tombol Ya/Ubah pada Story 1 sudah ada; fitur "ubah catatan yang sudah tersimpan" (Story 4) belum.
- PR #30 (`feat`: tolak uang bulanan di bawah Rp100.000) memperkuat validasi pengaturan Story 2; ujinya di `tests/test_bot_flow.py` (juga menguji `handle_text` dan `on_confirm`).
- PR #31 (`chore`: skrip ukur latensi Telegram dan ignore `*.session*`) tidak terkait satu story. PR ini bukti NFR kinerja (konfirmasi < 3 detik); lihat [bukti-pengujian.md](bukti-pengujian.md). Tidak menutup issue dan tidak mengubah kode bot.
