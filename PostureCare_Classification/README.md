
# PostureCare Classification Service

## 1. Deskripsi

Classification Service merupakan komponen klasifikasi
postur duduk pada sistem PostureCare.

Layanan ini menggunakan FastAPI dan model Support
Vector Classifier (SVC) untuk mengklasifikasikan
empat kategori postur duduk berdasarkan tiga fitur
geometris hasil adaptasi metode ALIGN.

## 2. Pengembang

- Zalfa: Dataset, ekstraksi fitur, model klasifikasi,
  Classification API, dan pengujian model.
- Via: Frontend, monitoring, database, riwayat,
  rekomendasi AI, dan integrasi sistem.

## 3. Model Klasifikasi

- Algoritma: Support Vector Classifier (SVC)
- Kernel: RBF
- C: 100
- Gamma: 0.1
- Preprocessing: StandardScaler
- Jumlah fitur: 3
- Jumlah kelas: 4
- Model version: svc-3features-v1
- Scikit-learn: 1.6.1

Model disimpan dalam bentuk pipeline:

models/candidate_model_SVC.pkl

StandardScaler sudah termasuk dalam pipeline.
Frontend tidak perlu melakukan standardisasi ulang.

## 4. Pemetaan Kelas

| ID | Postur |
|----|--------|
| 0 | tegak |
| 1 | membungkuk |
| 2 | condong_kiri |
| 3 | condong_kanan |

## 5. Ekstraksi Fitur

Ekstraksi fitur menggunakan MediaPipe world landmarks.

Landmark yang digunakan:

- Right ear: index 8
- Right shoulder: index 12
- Right hip: index 24

Fitur yang digunakan:

1. offset
   Selisih absolut koordinat X telinga kanan dan
   pinggul kanan dalam meter.

2. neck_inclination
   Sudut vektor bahu kanan menuju telinga kanan
   terhadap arah vertikal ke atas dalam derajat.

3. torso_inclination
   Sudut vektor pinggul kanan menuju bahu kanan
   terhadap arah vertikal ke atas dalam derajat.

Perhitungan sudut menggunakan bidang XY dengan
referensi vertikal ke atas (0, -1).

Implementasi Python:

feature_extraction.py

Implementasi JavaScript:

frontend/feature_extraction.mjs

Gunakan world landmarks, bukan normalized landmarks.

Jangan membalik koordinat landmark karena efek
mirror pada tampilan webcam.

## 6. Instalasi

Gunakan Python 3.13 dengan environment terpisah.

Buka folder PostureCare_Classification.

Buat virtual environment:

    python -m venv .venv

Aktifkan environment pada Windows PowerShell:

    .\.venv\Scripts\Activate.ps1

Instal dependensi:

    python -m pip install -r requirements.txt

Periksa dependensi:

    python -m pip check

## 7. Menjalankan Classification API

Jalankan perintah:

    python -m uvicorn main:app --host 127.0.0.1 --port 8000

Health check:

    http://127.0.0.1:8000/health

Swagger documentation:

    http://127.0.0.1:8000/docs

## 8. API Contract

### GET /health

Digunakan untuk memeriksa kesiapan layanan dan model.

### POST /predict

Content-Type: application/json

Contoh request:

    {
      "offset": 0.0425,
      "neck_inclination": 12.35,
      "torso_inclination": 8.71
    }

Contoh response:

    {
      "status": "success",
      "prediction": 3,
      "posture": "condong_kanan",
      "model_version": "svc-3features-v1"
    }

Ketentuan input:

- offset harus lebih besar atau sama dengan 0.
- neck_inclination berada pada rentang 0-180.
- torso_inclination berada pada rentang 0-180.
- Seluruh nilai harus numerik dan finite.
- Ketiga fitur wajib tersedia.
- Fitur tambahan tidak diperbolehkan.

HTTP status:

- 200: Prediksi berhasil.
- 422: Input tidak valid.
- 500: Kesalahan internal layanan.

## 9. Integrasi Frontend

Alur klasifikasi:

Webcam
-> MediaPipe Pose Landmarker
-> World Landmarks
-> Ekstraksi Tiga Fitur
-> Classification API
-> StandardScaler
-> SVC
-> Hasil Klasifikasi

Frontend hanya mengirimkan tiga nilai fitur.
Gambar webcam tidak dikirim ke Classification API.

Gunakan MediaPipe Pose Landmarker Heavy sebagai
konfigurasi awal untuk menjaga kesesuaian dengan
dataset penelitian.

Penggunaan varian Lite atau Full memerlukan
pengujian kesesuaian tambahan.

Jangan melakukan prediksi ketika landmark pengguna
tidak tersedia atau tidak valid.

Alamat 127.0.0.1 hanya dapat digunakan apabila
frontend dan layanan klasifikasi berada pada
perangkat yang sama.

Konfigurasi CORS atau reverse proxy perlu
disesuaikan dengan arsitektur integrasi.

## 10. Hasil Evaluasi Model

Jumlah sampel testing: 1274

| Metrik | Hasil |
|--------|-------|
| Accuracy | 74.4113% |
| Macro Precision | 74.9822% |
| Macro Recall | 74.6588% |
| Macro F1-score | 74.7477% |

Prediksi benar: 948
Prediksi salah: 326

## 11. Hasil Pengujian Implementasi

| Pengujian | Hasil |
|-----------|-------|
| Konsistensi model lokal | 1274/1274 |
| Konsistensi prediksi API | 1274/1274 |
| Unit test Python | 4/4 |
| Unit test JavaScript | 8/8 |
| Validasi input API | 12/12 |
| Konsistensi fitur Python | 3822/3822 |
| Konsistensi fitur JavaScript | 3822/3822 |
| Konsistensi JavaScript ke API | 1274/1274 |

Toleransi absolut perbandingan fitur: 1e-8.

## 12. Latency API Lokal

| Parameter | Hasil |
|-----------|-------|
| Mean | 3.7386 ms |
| Median | 3.4854 ms |
| P95 | 5.8047 ms |
| Minimum | 2.1650 ms |
| Maximum | 25.0222 ms |

Latency tersebut merupakan waktu request API lokal,
belum termasuk pose estimation, pengambilan frame,
dan rendering frontend.

## 13. Pengujian

Unit test ekstraksi fitur Python:

    python feature_extraction.py

Unit test ekstraksi fitur JavaScript:

    node frontend/test_feature_extraction.mjs

Validasi model:

    python validate_model.py

Pengujian API:

    python test_api.py

Validasi fitur Python:

    python validate_features.py

Validasi fitur JavaScript dan API:

    node frontend/validate_features.mjs

Pengujian dataset membutuhkan file privat:

- tests/test.csv
- tests/final_testing_predictions_4_algoritma.csv

File tersebut tidak disertakan dalam repository
untuk menjaga kerahasiaan data penelitian.

Jalankan validasi Python sebelum validasi JavaScript
agar file feature_test_samples.json tersedia.

Server FastAPI harus berjalan saat pengujian
yang membutuhkan endpoint API.

## 14. Target Integrasi

Classification Service akan diintegrasikan dengan
backend utama PostureCare yang menangani:

- Monitoring API
- Classification API
- History API
- Result API
- PostgreSQL
- AI Recommendation

Integrasi harus mempertahankan pipeline model,
urutan fitur, pemetaan kelas, dan API contract
yang telah divalidasi.

## 15. Status Pengembangan

- [x] Training dan evaluasi model
- [x] Implementasi Classification API
- [x] Ekstraksi fitur Python
- [x] Ekstraksi fitur JavaScript
- [x] Validasi konsistensi model
- [x] Pengujian API
- [x] Validasi fitur menggunakan dataset asli
- [x] Push source code ke GitHub
- [ ] Integrasi backend utama
- [ ] Integrasi frontend
- [ ] Pengujian webcam real-time
- [ ] Evaluasi sistem terintegrasi

Pengujian konsistensi implementasi menggunakan
dataset testing yang sama dengan eksperimen offline.
Pengujian tersebut bukan evaluasi akurasi independen.

Branch: fitur-klasifikasi
Implementation checkpoint: 1220dd2
Tanggal checkpoint: 15 Desember 2026
