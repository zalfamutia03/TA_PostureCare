
# PostureCare Backend

Backend REST API untuk Sistem Monitoring dan Klasifikasi
Postur Duduk Menggunakan Pose Estimation Berbasis Web.

PostureCare menyediakan layanan monitoring postur duduk,
klasifikasi postur, penyimpanan hasil monitoring, riwayat
monitoring, dan rekomendasi ergonomi berdasarkan hasil
monitoring pengguna.

## Teknologi

- Python 3.13
- FastAPI
- Uvicorn
- SQLAlchemy
- PostgreSQL 17
- Psycopg 3
- Pydantic
- Python-dotenv
- NumPy
- Pandas
- Scikit-learn
- Joblib
- Google Gen AI SDK
- Gemini API
- Pytest
- HTTPX

## Struktur Folder

    backend/
    |-- app/
    |   |-- models/
    |   |-- routers/
    |   |-- schemas/
    |   |-- services/
    |   |-- config.py
    |   |-- database.py
    |   `-- main.py
    |-- artifacts/
    |   `-- candidate_model_SVC.pkl
    |-- tests/
    |-- .env.example
    |-- requirements.txt
    `-- README.md

## Instalasi

Jalankan perintah berikut dari folder backend
menggunakan PowerShell.

```powershell
python -m venv .venv

& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

Periksa dependencies yang telah terinstal.

```powershell
& ".\.venv\Scripts\python.exe" -m pip check
```

## Konfigurasi Environment

Untuk instalasi baru, salin file .env.example
menjadi .env.

```powershell
Copy-Item .env.example .env
```

Sesuaikan konfigurasi berikut dengan environment lokal.

| Variabel | Nilai atau keterangan |
|----------|----------------------|
| APP_NAME | PostureCare API |
| APP_VERSION | 1.0.0 |
| APP_ENV | development |
| DB_HOST | localhost |
| DB_PORT | 5433 |
| DB_NAME | posturecare |
| DB_USER | Username PostgreSQL |
| DB_PASSWORD | Password PostgreSQL |
| GEMINI_API_KEY | API key Gemini |
| GEMINI_MODEL | gemini-3.5-flash-lite |
| GEMINI_TIMEOUT_MS | 30000 |

File .env berisi konfigurasi lokal dan kredensial
sehingga tidak boleh diunggah ke GitHub.

File .env.example digunakan sebagai template
konfigurasi tanpa kredensial asli.

## Konfigurasi Database

- Database: posturecare
- Host: localhost
- Port: 5433
- Database driver: Psycopg 3
- ORM: SQLAlchemy

Pastikan PostgreSQL berjalan dan database telah
dibuat sebelum menjalankan backend.

Skema dan pengujian database tersedia pada folder
database di root repository.

### Struktur Tabel

| Tabel | Jumlah kolom | Fungsi |
|-------|--------------|--------|
| monitoring_sessions | 7 | Menyimpan sesi monitoring |
| posture_summaries | 4 | Menyimpan rekap durasi postur |
| warning_summaries | 4 | Menyimpan rekap peringatan |
| ai_recommendations | 4 | Menyimpan rekomendasi AI |
| Total | 19 | |

Database menggunakan primary key, foreign key,
unique constraint, dan check constraint untuk
menjaga integritas data.

Setiap sesi monitoring dapat memiliki maksimal
satu rekomendasi AI.

## Menjalankan Backend

```powershell
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Backend dapat diakses melalui:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

## Daftar Endpoint

### General

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| GET | / | Informasi API |
| GET | /health | Pemeriksaan server |
| GET | /health/db | Pemeriksaan koneksi database |
| GET | /docs | Dokumentasi Swagger UI |

### Monitoring

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| POST | /sessions | Membuat sesi monitoring |
| PATCH | /sessions/{session_id}/end | Menyelesaikan sesi |
| PUT | /sessions/{session_id}/postures | Menyimpan rekap postur |
| PUT | /sessions/{session_id}/warnings | Menyimpan rekap peringatan |
| GET | /sessions/{session_id}/results | Mengambil hasil monitoring |

### History

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| GET | /sessions | Mengambil riwayat monitoring |
| GET | /sessions/{session_id} | Mengambil detail riwayat |

### Classification

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| GET | /classification/health | Pemeriksaan model klasifikasi |
| POST | /classification/predict | Prediksi kategori postur |

### AI Recommendation

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| POST | /sessions/{session_id}/recommendation | Membuat atau mengambil rekomendasi AI |

Endpoint yang mengakses data sesi pengguna
menggunakan header X-Device-ID dengan format UUID.

Identitas perangkat digunakan untuk membatasi
akses data berdasarkan perangkat atau browser,
bukan sebagai mekanisme autentikasi pengguna.

## Model Klasifikasi Postur

Model klasifikasi menggunakan Support Vector
Classifier (SVC) dengan StandardScaler.

### Konfigurasi Model

- Algorithm: Support Vector Classifier
- Kernel: RBF
- C: 100
- Gamma: 0.1
- Scikit-learn: 1.6.1
- Model version: svc-3features-v1
- Jumlah fitur: 3
- Jumlah kelas: 4

### Fitur Geometris

1. Offset antara telinga kanan dan pinggul kanan.
2. Neck inclination.
3. Torso inclination.

Fitur dihitung menggunakan world landmarks
dari MediaPipe Pose Landmarker.

### Kategori Postur

| Label | Keluaran model | Kategori database |
|-------|----------------|-------------------|
| 0 | tegak | tegak |
| 1 | membungkuk | membungkuk_ke_depan |
| 2 | condong_kiri | condong_ke_kiri |
| 3 | condong_kanan | condong_ke_kanan |

### Contoh Request Prediksi

POST /classification/predict

```json
{
  "offset": 0.0425,
  "neck_inclination": 12.35,
  "torso_inclination": 8.71
}
```

Contoh respons:

```json
{
  "status": "success",
  "prediction": 3,
  "posture": "condong_kanan",
  "model_version": "svc-3features-v1"
}
```

Model dimuat saat backend dijalankan dan digunakan
untuk melayani permintaan prediksi.

## Rekomendasi AI

Rekomendasi ergonomi dihasilkan menggunakan
Gemini API berdasarkan rekap hasil monitoring.

### Konfigurasi Gemini

| Parameter | Nilai |
|-----------|-------|
| SDK | Google Gen AI |
| Model | gemini-3.5-flash-lite |
| Temperature | 0.3 |
| Max output tokens | 1024 |
| Request timeout | 30000 ms |
| Bahasa rekomendasi | Indonesia |

Timeout merupakan konfigurasi request SDK dan
bukan jaminan batas waktu keseluruhan apabila
terjadi retry.

### Data Masukan

Data yang digunakan untuk menyusun prompt meliputi:

- Durasi monitoring.
- Durasi postur terklasifikasi.
- Durasi tidak terklasifikasi.
- Durasi dan frekuensi istirahat.
- Persentase postur baik dan buruk.
- Rekap durasi setiap kategori postur.
- Postur buruk dominan.
- Rekap jumlah peringatan.

Gambar webcam, koordinat landmark, identitas
perangkat, dan ID sesi tidak disertakan dalam
prompt rekomendasi Gemini.

Rekomendasi berisi evaluasi singkat dan saran
ergonomi praktis, bukan diagnosis medis.

### Alur Rekomendasi

1. Pengguna menyelesaikan sesi monitoring.
2. Backend memvalidasi sesi dan identitas perangkat.
3. Backend mengunci baris sesi menggunakan row lock.
4. Backend memeriksa rekomendasi yang sudah tersimpan.
5. Jika tersedia, rekomendasi lama dikembalikan.
6. Jika belum tersedia, backend memvalidasi data postur.
7. Backend menyusun prompt berdasarkan hasil monitoring.
8. Gemini menghasilkan rekomendasi ergonomi.
9. Rekomendasi disimpan ke database.
10. Backend mengembalikan hasil rekomendasi.

### Aturan Rekomendasi

- Sesi monitoring harus sudah selesai.
- Sesi harus sesuai dengan identitas perangkat.
- Data postur terklasifikasi harus tersedia.
- Maksimal satu rekomendasi tersimpan per sesi.
- Rekomendasi yang sudah tersimpan digunakan kembali.
- Permintaan bersamaan dikendalikan menggunakan
  PostgreSQL row-level locking.
- Kegagalan generasi tidak menyimpan rekomendasi kosong.
- Pengguna dapat mencoba kembali setelah kegagalan.

### Contoh Request

POST /sessions/{session_id}/recommendation

Header:

    X-Device-ID: <device-uuid>

Endpoint tidak memerlukan request body.

Contoh respons:

```json
{
  "id": 1,
  "session_id": 1,
  "recommendation": "Pertahankan posisi duduk tegak dan lakukan peregangan secara berkala.",
  "created_at": "2026-12-19T05:00:00Z"
}
```

Respons di atas merupakan contoh format data.

### Penanganan Error

| HTTP Status | Keterangan |
|-------------|------------|
| 200 | Rekomendasi berhasil dibuat atau tersedia |
| 404 | Sesi tidak ditemukan atau perangkat tidak sesuai |
| 409 | Sesi monitoring belum selesai |
| 422 | Data postur tidak tersedia atau input tidak valid |
| 429 | Rate limit Gemini terlampaui |
| 500 | Kegagalan database |
| 502 | Kegagalan generasi rekomendasi |
| 503 | Konfigurasi Gemini tidak tersedia |
| 504 | Permintaan Gemini mengalami timeout |

## Pengujian Backend

Pengujian dilakukan menggunakan Pytest,
FastAPI TestClient, mock Gemini, dan PostgreSQL.

### Menjalankan Seluruh Pengujian

```powershell
& ".\.venv\Scripts\python.exe" -m pytest -v
```

Gunakan database pengembangan atau pengujian,
bukan database produksi.

### Menjalankan Pengujian Rekomendasi AI

```powershell
& ".\.venv\Scripts\python.exe" -m pytest tests/test_gemini_service.py tests/test_ai_recommendation_api.py -v
```

### Menjalankan Concurrency Testing

```powershell
& ".\.venv\Scripts\python.exe" -m pytest tests/test_ai_concurrency.py -v -s
```

Concurrency testing menggunakan dua koneksi
PostgreSQL terpisah dan mock Gemini.

Data simulasi dibuat menggunakan transaksi nyata
dan dibersihkan setelah pengujian selesai.

### Rekap Hasil Pengujian

Pembaruan pengujian: 19 Desember 2026.

| Kelompok pengujian | Jumlah | Status |
|--------------------|--------|--------|
| Backend monitoring dan database | 93 | PASS |
| Gemini Service | 18 | PASS |
| AI Recommendation API | 16 | PASS |
| AI Concurrency | 1 | PASS |
| Total | 128 | PASS |

### Final Regression Testing

Final regression testing dilakukan pada
19 Desember 2026.

| Parameter | Hasil |
|-----------|-------|
| Total pengujian | 128 |
| Pengujian berhasil | 128 |
| Pengujian gagal | 0 |
| Tingkat kelulusan | 100% |
| Waktu pengujian | 10.47 detik |
| Dependency check | PASS |

Seluruh 128 pengujian berhasil dijalankan
dalam satu eksekusi.

Hasil terminal:

    128 passed in 10.47s

Hasil pemeriksaan dependencies:

    No broken requirements found.

Tidak ditemukan kegagalan pengujian maupun
konflik dependencies.

Tingkat kelulusan pengujian merupakan hasil
automated testing backend, bukan akurasi
model klasifikasi postur.

### Hasil Concurrency Testing

| Parameter | Hasil |
|-----------|-------|
| Permintaan bersamaan | 2 |
| PostgreSQL row lock | PASS |
| Pemanggilan mock Gemini | 1 |
| Rekomendasi tersimpan | 1 |
| Konsistensi respons | PASS |

Pengujian konkurensi dilakukan pada tingkat
service dengan koneksi PostgreSQL nyata.

### Live Integration Testing

Integrasi Gemini API telah diuji menggunakan
data simulasi hasil monitoring.

| Parameter | Hasil |
|-----------|-------|
| Generasi rekomendasi Gemini | PASS |
| HTTP status | 200 |
| Penyimpanan rekomendasi | PASS |
| Pengambilan rekomendasi tersimpan | PASS |
| Pencegahan duplikasi | PASS |
| Integrasi hasil monitoring | PASS |
| Waktu respons satu percobaan | 5.74 detik |

Pengujian dilakukan pada 18 Desember 2026.
Waktu respons merupakan hasil satu percobaan,
bukan rata-rata performa sistem.

### Pemeriksaan Keamanan Konfigurasi

| Pemeriksaan | Status |
|-------------|--------|
| File .env diabaikan Git | PASS |
| File .env tidak dilacak Git | PASS |
| DB_PASSWORD pada .env.example kosong | PASS |
| GEMINI_API_KEY pada .env.example kosong | PASS |
| Konfigurasi Gemini tersedia | PASS |
| Konfigurasi timeout efektif | PASS |

Pemeriksaan dilakukan terhadap konfigurasi
lokal saat ini dan tidak mencakup seluruh
riwayat commit Git.

## Status Pengembangan

| Fitur | Status |
|-------|--------|
| Inisialisasi backend | Selesai |
| Koneksi PostgreSQL | Selesai |
| Struktur dan pengujian database | Selesai |
| Model ORM | Selesai |
| REST API monitoring | Selesai |
| REST API hasil monitoring | Selesai |
| REST API riwayat monitoring | Selesai |
| Integrasi model klasifikasi SVC | Selesai |
| Integrasi dasar frontend dan backend | Selesai |
| Implementasi klasifikasi pada frontend | Diimplementasikan, menunggu pengujian webcam |
| Rekap durasi dan peringatan real-time | Belum selesai |
| Integrasi Gemini API pada backend | Selesai |
| Penyimpanan rekomendasi AI | Selesai |
| Penanganan error Gemini | Selesai |
| Pengujian konkurensi rekomendasi AI | Selesai |
| Final regression testing backend | Selesai |
| Integrasi rekomendasi AI pada frontend | Belum selesai |
| Integrasi halaman hasil dan riwayat | Belum selesai |
| Pengujian end-to-end | Belum selesai |
| Deployment | Belum dilakukan |

## Catatan Pengembangan

- Pengujian klasifikasi real-time menggunakan webcam
  masih perlu dilakukan.
- Integrasi frontend untuk hasil monitoring,
  riwayat, dan rekomendasi AI masih dalam pengembangan.
- Ketersediaan Gemini API bergantung pada konfigurasi,
  koneksi internet, dan kuota project.
- Row lock mencegah generasi bersamaan pada sesi
  yang sama dalam skenario yang telah diuji.
- Kegagalan setelah generasi Gemini tetapi sebelum
  commit database dapat menyebabkan generasi ulang.
- Kredensial harus disimpan pada environment lokal
  dan tidak boleh disertakan dalam repository.
- Validasi ergonomi dan pengujian end-to-end
  diperlukan sebelum sistem digunakan secara luas.
