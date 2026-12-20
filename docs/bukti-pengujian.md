# Bukti pengujian

Ringkasan bukti untuk requirements non-fungsional (kinerja, akurasi) dan kebenaran Safe-to-Spend. Semua angka berasal dari hasil uji, dengan batasan yang dicatat di tiap bagian.

| Aspek | Target | Hasil |
|---|---|---|
| Kinerja | Konfirmasi < 3 detik | Rata-rata 0,75 / 0,55 / 0,94 dtk (S1 / S2 / S3); maksimum 1,40 / 0,94 / 1,11 dtk; lulus 10/10 di tiap skenario |
| Akurasi parser | Nominal benar >= 95% | Nominal 59/59 (100%), in-sample |
| Safe-to-Spend | Cocok dengan hitung manual | 3 dari 3 skenario cocok |
| Test otomatis | Semua lulus | 163 test lulus, `ruff check` lolos, CI hijau |
| Smoke test manual | Semua langkah lulus | 18 dari 18 langkah lulus |

## 1. Kinerja

Waktu diukur dengan `scripts/ukur_telegram.py` (klien Telegram): dari pesan terkirim sampai balasan diterima. n = 10 per skenario, 1 sampel pemanasan tidak dihitung. Bot dan skrip ukur dijalankan di satu laptop, yaitu laptop RayzeL (milik Rayzel), dengan jaringan Wi-Fi. Semua angka dalam detik.

- **S1:** catat langsung (`nasi padang 18k`).
- **S2:** tombol Ya/Ubah muncul (`es teh 2 gelas 10k`).
- **S3:** tekan **Ya** sampai pesan berubah menjadi "Tercatat".

| Sampel | S1 | S2 | S3 |
|---|---|---|---|
| 1 | 0,48 | 0,46 | 0,81 |
| 2 | 0,52 | 0,49 | 0,80 |
| 3 | 0,50 | 0,47 | 0,82 |
| 4 | 0,56 | 0,50 | 0,82 |
| 5 | 0,56 | 0,54 | 1,04 |
| 6 | 1,40 | 0,94 | 1,11 |
| 7 | 0,54 | 0,46 | 0,97 |
| 8 | 1,07 | 0,58 | 1,04 |
| 9 | 1,34 | 0,57 | 0,90 |
| 10 | 0,57 | 0,53 | 1,07 |
| **Rata-rata** | **0,75** | **0,55** | **0,94** |
| **Maksimum** | **1,40** | **0,94** | **1,11** |
| **Lulus < 3 dtk** | **10/10** | **10/10** | **10/10** |

Batasan: ini waktu respons bot, belum termasuk waktu pengguna mengetik. Hasil bisa berbeda di hosting atau jaringan lain.

## 2. Akurasi parser

59 contoh pesan uji (`CASES` di `tests/test_parser.py`): format `18k`, `20rb`, `1,5jt`, `Rp 12.500`, slang `ceban`, `goceng`, `sejuta`, `setengah juta`, `20rban`, dan kasus ragu.

| Yang diperiksa | Hasil | Jumlah contoh yang diperiksa |
|---|---|---|
| Nominal | 59/59 benar (100%) | 59 |
| Status yakin/ragu | 59/59 sesuai harapan | 59 |
| Kategori | 54/54 benar | 54 |

Nominal dan status yakin diperiksa pada 59 contoh; kategori pada 54 contoh. Lima contoh kasus ragu memang diharapkan tanpa kategori, sehingga kategorinya tidak dibandingkan.

Cara memperoleh angka:

- Angka 59/59 berasal dari skrip sekali pakai yang membaca daftar `CASES`.
- `pytest tests/test_parser.py -v -k accuracy` (`test_accuracy_at_least_95_percent`) hanya memeriksa ambang minimal 95% dan lulus (PASSED); perintah ini tidak mencetak persentase.

Batasan: contoh dibuat tim saat menyetel parser, jadi ini hasil in-sample dan belum menjamin akurasi pada pesan pengguna baru.

## 3. Safe-to-Spend: hitung manual vs bot

Rumus: `(budget - pengeluaran sebelum hari ini) // jumlah hari sampai kiriman berikutnya`. Hari ini dihitung, hari kiriman tidak.

| # | Budget | Terpakai | Kiriman | Hari ini | Perhitungan | Manual | Bot | Hasil |
|---|---|---|---|---|---|---|---|---|
| 1 | Rp1.500.000 | Rp300.000 | tgl 25 | 10 Des 2026 | 1.200.000 / 15 hari | Rp80.000 | Rp80.000 | Cocok |
| 2 | Rp1.000.000 | Rp0 | tgl 1 | 1 Mar 2026 (hari kiriman) | 1.000.000 / 31 hari | Rp32.258 | Rp32.258 | Cocok |
| 3 | Rp800.000 | Rp900.000 | tgl 5 | 20 Jun 2026 | -100.000 / 15 hari, dibulatkan ke bawah | -Rp6.667 | -Rp6.667 | Cocok |

## 4. Pengujian otomatis

163 test lulus, `ruff check` lolos, dan CI GitHub Actions (job `test`) hijau pada `main`. Perintah: `ruff check . && pytest`.

## 5. Smoke test manual di Telegram

18 dari 18 langkah lulus, termasuk `/bantuan` dan restart bot. Bukti screenshot ada di dokumen smoke test kelompok yang dilampirkan di slide atau Drive (tidak disimpan di repo).

Langkah 18 (restart): log terminal menunjukkan bot berhenti lalu dijalankan lagi dengan `DB_PATH` yang sama, dan `/sisa` setelah restart menampilkan terpakai Rp1.528.000 (18k + 10k + 1,5jt), sesuai catatan sebelum restart. Data tetap ada setelah restart.

## Menjalankan skrip ukur latensi

Skrip ini alat uji lokal, bukan bagian bot, jadi `telethon` sengaja tidak ada di `pyproject.toml`. Skrip memakai akun Telegram pengguna (bukan token bot).

```bash
pip install telethon
export TG_API_ID=...          # dari https://my.telegram.org
export TG_API_HASH=...
export BOT_USERNAME=...       # username bot tanpa @
python scripts/ukur_telegram.py
```

Bot harus sedang berjalan (`python -m uangsaku.main`). Login pertama membuat file `ukur.session` di folder kerja. File ini berisi sesi akun Telegram, sudah di-ignore lewat `*.session*`, dan **jangan pernah di-commit atau dibagikan**.
