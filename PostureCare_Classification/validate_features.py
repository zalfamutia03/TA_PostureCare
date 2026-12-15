
from pathlib import Path
import json

import numpy as np
import pandas as pd

from feature_extraction import (
    extract_three_features,
    FEATURE_NAMES
)

# ==================================================
# 1. KONFIGURASI
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
TEST_DIR = BASE_DIR / "tests"

RAW_PATH = TEST_DIR / "test.csv"

REFERENCE_PATH = (
    TEST_DIR
    / "final_testing_predictions_4_algoritma.csv"
)

TOLERANCE = 1e-8

LANDMARK_NAMES = [
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index"
]

COORD_COLUMNS = [
    f"{name}_{axis}"
    for name in LANDMARK_NAMES
    for axis in ["x", "y", "z"]
]

# ==================================================
# 2. LOAD DATASET
# ==================================================

raw = pd.read_csv(
    RAW_PATH,
    float_precision="round_trip"
)

reference = pd.read_csv(
    REFERENCE_PATH,
    float_precision="round_trip"
)

assert raw.shape == (1274, 104)
assert len(reference) == 1274

assert raw["master_id"].is_unique
assert reference["master_id"].is_unique

assert set(raw["master_id"]) == set(
    reference["master_id"]
)

assert set(COORD_COLUMNS).issubset(raw.columns)

# Samakan urutan berdasarkan master_id

reference = reference.set_index("master_id")

reference = reference.loc[
    raw["master_id"].tolist()
].reset_index()

np.testing.assert_array_equal(
    raw["label_4kelas"].to_numpy(),
    reference["label_4kelas"].to_numpy()
)

coordinates = raw[
    COORD_COLUMNS
].to_numpy(dtype=np.float64)

assert np.isfinite(coordinates).all()

coordinates = coordinates.reshape(-1, 33, 3)

print("=== VALIDASI DATASET ===")
print("Jumlah sampel:", len(raw))
print("Shape landmark:", coordinates.shape)
print("Master ID: VALID")
print("Label aktual: VALID")

# ==================================================
# 3. EKSTRAKSI FITUR PYTHON
# ==================================================

python_features = []

for landmarks in coordinates:

    features = extract_three_features(landmarks)

    python_features.append(features)

python_df = pd.DataFrame(python_features)

X_python = python_df[
    FEATURE_NAMES
].to_numpy(dtype=float)

X_reference = reference[
    FEATURE_NAMES
].to_numpy(dtype=float)

assert np.isfinite(X_python).all()
assert np.isfinite(X_reference).all()

# ==================================================
# 4. PERBANDINGAN DENGAN COLAB
# ==================================================

differences = np.abs(
    X_python - X_reference
)

summary = []

print("\n=== PYTHON VS COLAB ===")

for index, name in enumerate(FEATURE_NAMES):

    errors = differences[:, index]

    passed = int(
        (errors <= TOLERANCE).sum()
    )

    summary.append({
        "feature": name,
        "mean_absolute_difference": float(
            errors.mean()
        ),
        "max_absolute_difference": float(
            errors.max()
        ),
        "passed_samples": passed,
        "total_samples": len(raw)
    })

    print(f"\nFitur: {name}")
    print(f"Mean difference: {errors.mean():.12e}")
    print(f"Max difference: {errors.max():.12e}")
    print(f"Sesuai: {passed}/{len(raw)}")

np.testing.assert_allclose(
    X_python,
    X_reference,
    rtol=0,
    atol=TOLERANCE
)

# ==================================================
# 5. SIAPKAN DATA PENGUJIAN JAVASCRIPT
# ==================================================

javascript_samples = []

for i in range(len(raw)):

    landmarks = [
        {
            "x": float(point[0]),
            "y": float(point[1]),
            "z": float(point[2])
        }
        for point in coordinates[i]
    ]

    javascript_samples.append({

        "master_id": str(
            raw.iloc[i]["master_id"]
        ),

        "label_4kelas": int(
            raw.iloc[i]["label_4kelas"]
        ),

        "world_landmarks": landmarks,

        "reference_features": {

            name: float(
                reference.iloc[i][name]
            )

            for name in FEATURE_NAMES

        },

        "python_features": {

            name: float(
                python_df.iloc[i][name]
            )

            for name in FEATURE_NAMES

        },

        "expected_prediction": int(
            reference.iloc[i]["prediksi_SVC"]
        )

    })

# ==================================================
# 6. SIMPAN HASIL
# ==================================================

with open(
    TEST_DIR / "feature_test_samples.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        javascript_samples,
        file,
        ensure_ascii=False,
        allow_nan=False
    )

result_df = raw[
    ["master_id", "label_4kelas"]
].copy()

for i, name in enumerate(FEATURE_NAMES):

    result_df[f"{name}_colab"] = X_reference[:, i]

    result_df[f"{name}_python"] = X_python[:, i]

    result_df[f"{name}_difference"] = differences[:, i]

result_df.to_csv(
    TEST_DIR / "hasil_validasi_fitur_python.csv",
    index=False
)

report = {
    "total_samples": len(raw),
    "total_features": int(X_python.size),
    "absolute_tolerance": TOLERANCE,
    "maximum_absolute_difference": float(
        differences.max()
    ),
    "features": summary,
    "status": "LULUS"
}

with open(
    TEST_DIR / "feature_validation_python_report.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        report,
        file,
        indent=2,
        allow_nan=False
    )

print("\n=== KESIMPULAN ===")
print("Jumlah sampel:", len(raw))
print("Jumlah nilai fitur:", X_python.size)
print("Maximum difference:", differences.max())
print("Toleransi:", TOLERANCE)
print("STATUS: LULUS")
print("Data pengujian JavaScript berhasil dibuat.")
