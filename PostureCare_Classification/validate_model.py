
from pathlib import Path
import warnings
import hashlib
import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.exceptions import InconsistentVersionWarning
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

MODEL_PATH = (
    BASE_DIR / "models" / "candidate_model_SVC.pkl"
)

DATA_PATH = (
    BASE_DIR / "tests"
    / "final_testing_predictions_4_algoritma.csv"
)

FEATURES = [
    "offset",
    "neck_inclination",
    "torso_inclination"
]

LABELS = [0, 1, 2, 3]

CLASS_NAMES = [
    "Tegak",
    "Membungkuk",
    "Condong Kiri",
    "Condong Kanan"
]

# ==================================================
# 2. VALIDASI FILE DAN ENVIRONMENT
# ==================================================

print("=== VALIDASI ENVIRONMENT ===")

print("Scikit-learn:", sklearn.__version__)

assert sklearn.__version__ == "1.6.1"

assert MODEL_PATH.exists(), "File model tidak ditemukan"
assert DATA_PATH.exists(), "File testing tidak ditemukan"

print("File model: ditemukan")
print("File testing: ditemukan")

model_hash = hashlib.sha256(
    MODEL_PATH.read_bytes()
).hexdigest()

print("SHA256 model:", model_hash)

# ==================================================
# 3. LOAD PIPELINE SVC
# ==================================================

warnings.filterwarnings(
    "error",
    category=InconsistentVersionWarning
)

model = joblib.load(MODEL_PATH)

assert isinstance(model, Pipeline)

scaler = model.steps[0][1]
classifier = model.steps[-1][1]

assert len(model.steps) == 2
assert isinstance(scaler, StandardScaler)
assert isinstance(classifier, SVC)

assert model.n_features_in_ == 3

assert classifier.kernel == "rbf"
assert classifier.C == 100
assert classifier.gamma == 0.1

assert np.array_equal(
    classifier.classes_,
    LABELS
)

print("\n=== VALIDASI PIPELINE ===")

print("Pipeline:", model)
print("Jumlah fitur:", model.n_features_in_)
print("Kernel:", classifier.kernel)
print("C:", classifier.C)
print("Gamma:", classifier.gamma)
print("Kelas:", classifier.classes_)

# ==================================================
# 4. LOAD DATA TESTING
# ==================================================

df = pd.read_csv(
    DATA_PATH,
    float_precision="round_trip"
)

assert len(df) == 1274
assert df["master_id"].is_unique

required_columns = FEATURES + [
    "label_4kelas",
    "prediksi_SVC"
]

assert set(required_columns).issubset(df.columns)

X_test = df[FEATURES].to_numpy(dtype=np.float64)

y_true = df["label_4kelas"].to_numpy(dtype=int)

y_colab = df["prediksi_SVC"].to_numpy(dtype=int)

assert np.isfinite(X_test).all()

assert set(y_true).issubset(LABELS)
assert set(y_colab).issubset(LABELS)

print("\n=== VALIDASI DATA TESTING ===")

print("Jumlah sampel:", len(df))
print("Shape fitur:", X_test.shape)
print("Missing value fitur:", np.isnan(X_test).sum())

# ==================================================
# 5. PREDIKSI MODEL DI LAPTOP
# ==================================================

# Tidak melakukan training ulang.
# Tidak melakukan scaling manual.
# StandardScaler sudah berada dalam pipeline.

if hasattr(model, "feature_names_in_"):

    assert list(model.feature_names_in_) == FEATURES

    y_local = model.predict(df[FEATURES])

else:

    y_local = model.predict(X_test)

y_local = np.asarray(y_local, dtype=int)

# ==================================================
# 6. KESESUAIAN PREDIKSI LAPTOP DAN COLAB
# ==================================================

matches = y_local == y_colab

jumlah_sesuai = int(matches.sum())
jumlah_berbeda = int((~matches).sum())

consistency = matches.mean() * 100

print("\n=== KONSISTENSI PREDIKSI ===")

print("Total sampel:", len(df))
print("Prediksi sesuai:", jumlah_sesuai)
print("Prediksi berbeda:", jumlah_berbeda)
print(f"Konsistensi: {consistency:.4f}%")

# ==================================================
# 7. EVALUASI PERFORMA SVC
# ==================================================

accuracy = accuracy_score(
    y_true, y_local
) * 100

precision = precision_score(
    y_true,
    y_local,
    labels=LABELS,
    average="macro",
    zero_division=0
) * 100

recall = recall_score(
    y_true,
    y_local,
    labels=LABELS,
    average="macro",
    zero_division=0
) * 100

macro_f1 = f1_score(
    y_true,
    y_local,
    labels=LABELS,
    average="macro",
    zero_division=0
) * 100

correct = int((y_true == y_local).sum())
incorrect = int((y_true != y_local).sum())

print("\n=== HASIL TESTING SVC LOKAL ===")

print("Prediksi benar:", correct)
print("Prediksi salah:", incorrect)
print(f"Accuracy: {accuracy:.4f}%")
print(f"Macro Precision: {precision:.4f}%")
print(f"Macro Recall: {recall:.4f}%")
print(f"Macro F1: {macro_f1:.4f}%")

# ==================================================
# 8. CONFUSION MATRIX
# ==================================================

cm = confusion_matrix(
    y_true,
    y_local,
    labels=LABELS
)

cm_df = pd.DataFrame(
    cm,
    index=CLASS_NAMES,
    columns=CLASS_NAMES
)

print("\n=== CONFUSION MATRIX ===")

print(cm_df.to_string())

# ==================================================
# 9. SIMPAN HASIL VALIDASI
# ==================================================

result = df.copy()

result["prediksi_SVC_lokal"] = y_local
result["sesuai_dengan_colab"] = matches

OUTPUT_PATH = (
    BASE_DIR / "tests" / "hasil_validasi_model.csv"
)

result.to_csv(
    OUTPUT_PATH,
    index=False
)

# ==================================================
# 10. KESIMPULAN
# ==================================================

print("\n=== KESIMPULAN VALIDASI ===")

if jumlah_berbeda == 0 and correct == 948:

    print("STATUS: LULUS")
    print("Seluruh prediksi lokal identik dengan Colab.")
    print("Model SVC siap dilanjutkan ke pembuatan API.")

else:

    print("STATUS: BELUM LULUS")
    print("Perlu investigasi perbedaan prediksi.")

print("Hasil validasi:", OUTPUT_PATH)
