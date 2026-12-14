
# PostureCare Database

Database untuk Sistem Monitoring dan Klasifikasi
Postur Duduk Menggunakan Pose Estimation Berbasis Web.

## 1. Teknologi Database

- DBMS: PostgreSQL
- Version: 17.12
- Database Name: posturecare
- Host: localhost
- Port: 5433
- Username: postgres

Password database tidak disimpan dalam repository.

## 2. Struktur Database

Database PostureCare terdiri dari empat tabel:

| Tabel | Fungsi |
|---|---|
| monitoring_sessions | Menyimpan informasi sesi monitoring dan istirahat |
| posture_summaries | Menyimpan rekap durasi setiap kategori postur |
| warning_summaries | Menyimpan jumlah peringatan berdasarkan kategori postur buruk |
| ai_recommendations | Menyimpan hasil rekomendasi AI setiap sesi |

## 3. Database Specification

- Total Tables: 4
- Total Attributes: 19
- Primary Keys: 4
- Foreign Keys: 3
- UNIQUE Constraints: 3
- CHECK Constraints: 8
- Indexes: 8
- Identity Sequences: 4

## 4. Kategori Postur

Kategori postur yang digunakan:

- tegak
- membungkuk_ke_depan
- condong_ke_kiri
- condong_ke_kanan

Peringatan hanya berlaku untuk tiga kategori
postur buruk.

## 5. Business Rules

Perancangan database mengacu pada 20 business rules
PostureCare, dengan ketentuan utama:

- Sistem tidak memerlukan login dan registrasi.
- Riwayat monitoring dikelompokkan berdasarkan device_id.
- Setiap sesi memiliki identitas unik.
- Durasi monitoring dan istirahat disimpan dalam detik.
- Rekap postur disimpan berdasarkan kategori dan sesi.
- Peringatan disimpan berdasarkan kategori postur buruk.
- Frekuensi dan durasi istirahat direkap dalam satu sesi.
- Setiap sesi memiliki maksimal satu rekomendasi AI.
- Nilai durasi dan frekuensi tidak boleh negatif.
- Setiap data rekap harus memiliki referensi sesi yang valid.

Business rules terkait proses monitoring, klasifikasi,
peringatan, dan akses riwayat diimplementasikan lebih
lanjut pada tingkat aplikasi.

## 6. Database Files

| File | Deskripsi |
|---|---|
| schema.sql | Struktur database hasil ekspor PostgreSQL |
| test_database.sql | Script pengujian database |
| README.md | Dokumentasi database |

## 7. Database Setup

Pastikan PostgreSQL telah terinstal.

Buat database kosong dengan nama posturecare:

    CREATE DATABASE posturecare;

Jalankan dari terminal menggunakan psql:

    psql -h localhost -p 5433 -U postgres -d posturecare -v ON_ERROR_STOP=1 -f database/schema.sql

File schema.sql hanya perlu dijalankan pada database
baru yang belum memiliki struktur tabel PostureCare.

Sesuaikan port dan lokasi executable PostgreSQL
dengan konfigurasi perangkat masing-masing.

## 8. Database Testing

Jalankan script pengujian:

    psql -h localhost -p 5433 -U postgres -d posturecare -v ON_ERROR_STOP=1 -f database/test_database.sql

Pengujian menggunakan transaksi BEGIN dan ROLLBACK
agar data simulasi tidak tersimpan secara permanen.

## 9. Testing Results

| No | Test Scenario | Status |
|---|---|---|
| 1 | Valid data insertion | PASSED |
| 2 | Negative monitoring duration | PASSED |
| 3 | Duplicate posture summary | PASSED |
| 4 | Invalid posture category | PASSED |
| 5 | Invalid foreign key | PASSED |
| 6 | Duplicate AI recommendation | PASSED |
| 7 | Warning for upright posture | PASSED |
| 8 | Negative break duration | PASSED |
| 9 | Negative break count | PASSED |
| 10 | Invalid session end time | PASSED |
| 11 | Device history grouping | PASSED |

Total Tests: 11
Passed: 11
Failed: 0
Success Rate: 100%

## 10. Development Status

- Database design: Completed
- Database implementation: Completed
- Initial database testing: Completed
- Database documentation: Completed
- Backend integration: Pending
- Frontend integration: Pending
- Classification model integration: Pending
- AI recommendation integration: Pending

Pengujian database belum mencakup keamanan akses
antarperangkat, integrasi API, maupun pengujian
sistem secara end-to-end.
