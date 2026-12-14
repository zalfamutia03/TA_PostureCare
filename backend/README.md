
# PostureCare Backend

Backend REST API untuk Sistem Monitoring dan Klasifikasi
Postur Duduk Menggunakan Pose Estimation Berbasis Web.

## Teknologi

- Python 3.13
- FastAPI
- Uvicorn
- SQLAlchemy
- PostgreSQL 17
- Psycopg 3
- Python-dotenv
- Pytest
- HTTPX

## Struktur Folder

    backend/
    ├── app/
    │   ├── models/
    │   ├── routers/
    │   ├── schemas/
    │   ├── services/
    │   ├── config.py
    │   ├── database.py
    │   └── main.py
    ├── tests/
    ├── .env.example
    ├── requirements.txt
    └── README.md

## Instalasi

Jalankan dari folder backend menggunakan PowerShell.

    python -m venv .venv

    & ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt

## Konfigurasi Environment

Salin file .env.example menjadi .env.

    Copy-Item .env.example .env

Sesuaikan konfigurasi PostgreSQL dan password database.

File .env tidak boleh diunggah ke GitHub.

## Konfigurasi Database

- Database: posturecare
- Host: localhost
- Port: 5433
- Database driver: Psycopg 3
- ORM: SQLAlchemy

Skema database tersedia pada folder database di root repository.

## Menjalankan Backend

    & ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

## Endpoint

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| GET | / | Informasi API |
| GET | /health | Pemeriksaan server |
| GET | /health/db | Pemeriksaan koneksi database |
| GET | /docs | Swagger UI |

## Hasil Pengujian

Tanggal pengujian: 14 Desember 2026.

| Pengujian | Status |
|-----------|--------|
| Instalasi dependencies | PASS |
| Startup FastAPI | PASS |
| Root endpoint | PASS |
| Health check | PASS |
| Swagger UI | PASS |
| Koneksi PostgreSQL | PASS |
| Verifikasi empat tabel | PASS |
| Verifikasi 19 kolom | PASS |

## Tabel Database

| Tabel | Jumlah kolom |
|-------|--------------|
| monitoring_sessions | 7 |
| posture_summaries | 4 |
| warning_summaries | 4 |
| ai_recommendations | 4 |
| Total | 19 |

## Status Pengembangan

- Inisialisasi backend: selesai.
- Koneksi PostgreSQL: selesai.
- Verifikasi struktur dasar database: selesai.
- Model ORM: belum diimplementasikan.
- REST API monitoring: belum diimplementasikan.
- Integrasi model klasifikasi: belum diimplementasikan.
- Integrasi frontend: belum diimplementasikan.
- Integrasi rekomendasi AI: belum diimplementasikan.
