
from pathlib import Path
import json
import time

import httpx
import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

# ==================================================
# 1. KONFIGURASI
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

BASE_URL = "http://127.0.0.1:8000"

DATA_PATH = (
    BASE_DIR / "tests"
    / "final_testing_predictions_4_algoritma.csv"
)

OUTPUT_DIR = BASE_DIR / "tests"

FEATURES = [
    "offset",
    "neck_inclination",
    "torso_inclination"
]

LABELS = [0, 1, 2, 3]

CLASS_MAPPING = {
    0: "tegak",
    1: "membungkuk",
    2: "condong_kiri",
    3: "condong_kanan"
}

MODEL_VERSION = "svc-3features-v1"

# ==================================================
# 2. LOAD DATA TESTING
# ==================================================

df = pd.read_csv(
    DATA_PATH,
    float_precision="round_trip"
)

assert len(df) == 1274
assert df["master_id"].is_unique

assert np.isfinite(
    df[FEATURES].to_numpy(dtype=float)
).all()

print("=== DATA TESTING ===")
print("Jumlah sampel:", len(df))

records = []
invalid_results = []

with httpx.Client(
    base_url=BASE_URL,
    timeout=10.0,
    trust_env=False
) as client:

    # ==============================================
    # 3. HEALTH CHECK
    # ==============================================

    response = client.get("/classification/health")

    assert response.status_code == 200

    health = response.json()

    assert health["status"] == "ready"
    assert health["model_loaded"] is True
    assert health["algorithm"] == "SVC"
    assert health["model_version"] == MODEL_VERSION
    assert health["features"] == FEATURES

    assert health["classes"] == {
        str(k): v for k, v in CLASS_MAPPING.items()
    }

    print("\n=== HEALTH CHECK ===")
    print("STATUS: LULUS")

    # ==============================================
    # 4. WARM-UP API
    # ==============================================

    warmup_payload = {
        name: float(df.iloc[0][name])
        for name in FEATURES
    }

    for _ in range(5):

        response = client.post(
            "/classification/predict",
            json=warmup_payload
        )

        assert response.status_code == 200

    print("\nWarm-up: 5 request berhasil")

    # ==============================================
    # 5. TESTING SELURUH 1274 SAMPEL
    # ==============================================

    print("\n=== TESTING API ===")

    start_total = time.perf_counter()

    for i, row in df.iterrows():

        payload = {
            name: float(row[name])
            for name in FEATURES
        }

        start = time.perf_counter()

        response = client.post(
            "/classification/predict",
            json=payload
        )

        latency_ms = (
            time.perf_counter() - start
        ) * 1000

        assert response.status_code == 200, (
            f"Error pada sampel {i}: "
            f"{response.text}"
        )

        result = response.json()

        prediction = result["prediction"]

        assert type(prediction) is int
        assert prediction in LABELS
        assert result["status"] == "success"

        assert (
            result["posture"]
            == CLASS_MAPPING[prediction]
        )

        assert (
            result["model_version"]
            == MODEL_VERSION
        )

        records.append({

            "master_id": row["master_id"],

            "label_4kelas": int(
                row["label_4kelas"]
            ),

            "prediksi_colab": int(
                row["prediksi_SVC"]
            ),

            "prediksi_api": prediction,

            "sesuai_colab": (
                prediction
                == int(row["prediksi_SVC"])
            ),

            "latency_ms": latency_ms

        })

        if (i + 1) % 100 == 0:

            print(
                f"Progress: {i + 1}/1274"
            )

    total_seconds = (
        time.perf_counter() - start_total
    )

    print("Progress: 1274/1274")

    # ==============================================
    # 6. PENGUJIAN INPUT TIDAK VALID
    # ==============================================

    print("\n=== VALIDASI INPUT API ===")

    valid = {

        "offset": 0.04,

        "neck_inclination": 12.0,

        "torso_inclination": 8.0

    }

    invalid_cases = {

        "Offset negatif": {
            **valid, "offset": -0.1
        },

        "Sudut leher negatif": {
            **valid, "neck_inclination": -5
        },

        "Sudut leher lebih dari 180": {
            **valid, "neck_inclination": 181
        },

        "Sudut torso negatif": {
            **valid, "torso_inclination": -5
        },

        "Sudut torso lebih dari 180": {
            **valid, "torso_inclination": 181
        },

        "Fitur tidak lengkap": {
            "offset": 0.04
        },

        "Input string": {
            **valid, "offset": "invalid"
        },

        "Input string numerik": {
            **valid, "offset": "0.04"
        },

        "Input null": {
            **valid, "offset": None
        },

        "Input boolean": {
            **valid, "offset": True
        },

        "Fitur tambahan": {
            **valid, "extra_feature": 1
        },

        "JSON kosong": {}

    }

    for name, payload in invalid_cases.items():

        response = client.post(
            "/classification/predict",
            json=payload
        )

        passed = response.status_code == 422

        invalid_results.append({

            "pengujian": name,

            "expected_status": 422,

            "actual_status": response.status_code,

            "lulus": passed

        })

        print(
            name,
            "| HTTP", response.status_code,
            "|", "LULUS" if passed else "GAGAL"
        )

# ==================================================
# 7. KONSISTENSI PREDIKSI
# ==================================================

results = pd.DataFrame(records)

assert len(results) == 1274
assert results["master_id"].is_unique

matches = int(
    results["sesuai_colab"].sum()
)

mismatches = len(results) - matches

consistency = matches / len(results) * 100

print("\n=== KONSISTENSI API VS COLAB ===")

print("Total sampel:", len(results))
print("Prediksi sesuai:", matches)
print("Prediksi berbeda:", mismatches)
print(f"Konsistensi: {consistency:.4f}%")

# ==================================================
# 8. METRIK KLASIFIKASI
# ==================================================

y_true = results["label_4kelas"]
y_pred = results["prediksi_api"]

accuracy = accuracy_score(
    y_true, y_pred
) * 100

precision = precision_score(
    y_true, y_pred,
    labels=LABELS,
    average="macro",
    zero_division=0
) * 100

recall = recall_score(
    y_true, y_pred,
    labels=LABELS,
    average="macro",
    zero_division=0
) * 100

macro_f1 = f1_score(
    y_true, y_pred,
    labels=LABELS,
    average="macro",
    zero_division=0
) * 100

correct = int((y_true == y_pred).sum())

cm = confusion_matrix(
    y_true, y_pred,
    labels=LABELS
)

print("\n=== PERFORMA KLASIFIKASI API ===")

print("Prediksi benar:", correct)
print("Prediksi salah:", len(results) - correct)

print(f"Accuracy: {accuracy:.4f}%")
print(f"Macro Precision: {precision:.4f}%")
print(f"Macro Recall: {recall:.4f}%")
print(f"Macro F1: {macro_f1:.4f}%")

print("\nConfusion Matrix:")
print(cm)

# ==================================================
# 9. ANALISIS LATENCY
# ==================================================

latency = results["latency_ms"]

print("\n=== LATENCY API LOKAL ===")

print(f"Mean: {latency.mean():.4f} ms")
print(f"Median: {latency.median():.4f} ms")
print(f"P95: {latency.quantile(0.95):.4f} ms")
print(f"Minimum: {latency.min():.4f} ms")
print(f"Maximum: {latency.max():.4f} ms")
print(f"Total waktu: {total_seconds:.4f} detik")

# ==================================================
# 10. SIMPAN HASIL PENGUJIAN
# ==================================================

invalid_df = pd.DataFrame(invalid_results)

invalid_passed = bool(
    invalid_df["lulus"].all()
)

passed = bool(

    mismatches == 0

    and correct == 948

    and invalid_passed

)

report = {

    "model_version": MODEL_VERSION,

    "total_samples": len(results),

    "matching_predictions": matches,

    "different_predictions": mismatches,

    "consistency_percent": consistency,

    "accuracy": float(accuracy),

    "macro_precision": float(precision),

    "macro_recall": float(recall),

    "macro_f1": float(macro_f1),

    "confusion_matrix": cm.tolist(),

    "latency_ms": {

        "mean": float(latency.mean()),

        "median": float(latency.median()),

        "p95": float(latency.quantile(0.95)),

        "min": float(latency.min()),

        "max": float(latency.max())

    },

    "invalid_input_tests": len(invalid_df),

    "invalid_input_tests_passed": int(
        invalid_df["lulus"].sum()
    ),

    "total_seconds": total_seconds,

    "status": "LULUS" if passed else "GAGAL"

}

results.to_csv(
    OUTPUT_DIR / "hasil_testing_api_integrasi.csv",
    index=False
)

invalid_df.to_csv(
    OUTPUT_DIR / "hasil_validasi_input_api_integrasi.csv",
    index=False
)

with open(
    OUTPUT_DIR / "integrated_api_testing_report.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        report,
        f,
        indent=2,
        ensure_ascii=False,
        allow_nan=False
    )

print("\n=== KESIMPULAN TESTING API ===")

print("Konsistensi prediksi:", consistency, "%")

print(
    "Validasi input:",
    int(invalid_df["lulus"].sum()),
    "/",
    len(invalid_df)
)

print("STATUS:", report["status"])

print("\nHasil disimpan di folder tests.")

assert passed, "Pengujian API belum lulus."
