
# PostureCare REST API

## 1. Informasi Umum

- Project: PostureCare
- Framework: FastAPI
- Database: PostgreSQL 17.12
- ORM: SQLAlchemy
- Validation: Pydantic
- Database Driver: Psycopg
- API Version: 1.0.0
- Base URL: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs

## 2. Identifikasi Perangkat

PostureCare tidak menggunakan login dan registrasi.

Identitas anonim perangkat menggunakan UUID yang
disimpan pada localStorage browser dengan key:

posturecare_device_id

Device ID dikirim melalui request body ketika membuat
sesi dan melalui header X-Device-ID untuk mengakses
atau memperbarui sesi.

Identifikasi ini bukan autentikasi pengguna.

## 3. Daftar Endpoint

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | / | Informasi API |
| GET | /health | Pemeriksaan backend |
| GET | /health/db | Pemeriksaan database |
| POST | /sessions | Membuat sesi monitoring |
| PATCH | /sessions/{id}/end | Mengakhiri sesi |
| PUT | /sessions/{id}/postures | Menyimpan rekap postur |
| PUT | /sessions/{id}/warnings | Menyimpan rekap warning |
| GET | /sessions/{id}/results | Mengambil hasil analisis |
| GET | /sessions | Mengambil daftar riwayat |
| GET | /sessions/{id} | Mengambil detail riwayat |

## 4. Start Monitoring

Endpoint: POST /sessions

Request body:

{
  "device_id": "550e8400-e29b-41d4-a716-446655440000"
}

Response status: 201 Created

Backend menghasilkan ID sesi dan waktu mulai monitoring.

## 5. Posture Summary

Endpoint: PUT /sessions/{id}/postures

Header: X-Device-ID

Request body:

[
  {
    "posture_type": "tegak",
    "total_duration_seconds": 60
  },
  {
    "posture_type": "membungkuk_ke_depan",
    "total_duration_seconds": 20
  },
  {
    "posture_type": "condong_ke_kiri",
    "total_duration_seconds": 10
  },
  {
    "posture_type": "condong_ke_kanan",
    "total_duration_seconds": 10
  }
]

Response status: 200 OK

Request menggantikan seluruh rekap postur sebelumnya,
bukan menambahkan durasi secara kumulatif.

## 6. Warning Summary

Endpoint: PUT /sessions/{id}/warnings

Header: X-Device-ID

Request body:

[
  {
    "posture_type": "membungkuk_ke_depan",
    "warning_count": 3
  },
  {
    "posture_type": "condong_ke_kiri",
    "warning_count": 2
  },
  {
    "posture_type": "condong_ke_kanan",
    "warning_count": 1
  }
]

Response status: 200 OK

Warning hanya berlaku untuk kategori postur buruk.

Request menggantikan seluruh rekap warning sebelumnya.

## 7. End Monitoring

Endpoint: PATCH /sessions/{id}/end

Header: X-Device-ID

Request body:

{
  "monitoring_seconds": 120,
  "break_seconds": 20,
  "break_count": 2
}

Response status: 200 OK

Backend mencatat waktu berakhir sesi.

Total durasi postur tidak boleh melebihi durasi
monitoring.

Sesi yang telah selesai tidak dapat diakhiri ulang
atau diperbarui rekap postur dan warning-nya.

## 8. Monitoring Result

Endpoint: GET /sessions/{id}/results

Header: X-Device-ID

Response status: 200 OK

Informasi yang dikembalikan:

- Informasi sesi monitoring
- Rekap durasi postur
- Rekap warning
- Total durasi postur terklasifikasi
- Durasi tidak terklasifikasi
- Durasi postur baik
- Durasi postur buruk
- Persentase postur baik
- Persentase postur buruk
- Postur buruk terlama
- Total warning
- Status ketersediaan data postur
- Rekomendasi AI apabila tersedia

Persentase dihitung berdasarkan total durasi postur
yang berhasil diklasifikasikan.

Jika tidak terdapat durasi terklasifikasi,
persentase dikembalikan sebagai null.

## 9. Monitoring History

Endpoint: GET /sessions

Header: X-Device-ID

Query parameters:

- page: default 1
- page_size: default 8, maksimum 100

Contoh:

GET /sessions?page=1&page_size=8

Riwayat hanya menampilkan sesi selesai berdasarkan
identitas perangkat dan diurutkan dari terbaru.

## 10. Monitoring History Detail

Endpoint: GET /sessions/{id}

Header: X-Device-ID

Response status: 200 OK

Detail riwayat menggunakan service perhitungan
yang sama dengan hasil analisis monitoring.

## 11. HTTP Status Codes

| Code | Description |
|---|---|
| 200 | Request berhasil |
| 201 | Sesi berhasil dibuat |
| 404 | Sesi tidak ditemukan atau berbeda perangkat |
| 409 | Konflik status sesi |
| 422 | Data request tidak valid |
| 500 | Kesalahan internal backend |
| 503 | Koneksi database tidak tersedia |

## 12. Alur Penggunaan API

1. Frontend memperoleh Device ID.
2. Frontend membuat sesi monitoring.
3. Pengguna menjalankan monitoring.
4. Frontend menyimpan rekap postur.
5. Frontend menyimpan rekap warning.
6. Frontend mengakhiri sesi monitoring.
7. Frontend mengambil hasil analisis.
8. Pengguna dapat mengakses riwayat dan detail sesi.

## 13. Automated Testing

Pengujian menggunakan Pytest, FastAPI TestClient,
SQLAlchemy, dan PostgreSQL.

| Komponen | Jumlah Test |
|---|---|
| ORM Models | 10 |
| Pydantic Schemas | 26 |
| Start Monitoring | 5 |
| End Monitoring | 7 |
| Posture Summary | 11 |
| Warning Summary | 10 |
| Monitoring Result | 9 |
| History dan Detail | 15 |
| Total | 93 |

Perintah pengujian dari folder backend:

python -m pytest tests/ -q

Pengujian API menggunakan transaksi rollback untuk
mencegah data simulasi menetap dalam database.

Status terakhir terverifikasi: 69 pengujian berhasil.

Target setelah penambahan Result dan History API:
93 pengujian berhasil.

## 14. Pengembangan Selanjutnya

- Integrasi frontend dengan REST API
- Integrasi model klasifikasi postur
- Implementasi warning secara real-time
- Integrasi AI Recommendation
- Filter tanggal riwayat
- Pengujian sistem secara menyeluruh
- Deployment
