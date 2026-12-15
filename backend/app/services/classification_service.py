
from pathlib import Path
import hashlib
import warnings

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.exceptions import InconsistentVersionWarning
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


# ==================================================
# 1. KONFIGURASI MODEL
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR
    / "artifacts"
    / "candidate_model_SVC.pkl"
)

MODEL_VERSION = "svc-3features-v1"

EXPECTED_HASH = (
    "619d086fbe3ba3dd1b7159ba1a76799f968"
    "95161806dcf5b393d290646fe18cf"
)

FEATURE_NAMES = [
    "offset",
    "neck_inclination",
    "torso_inclination"
]

CLASS_MAPPING = {
    0: "tegak",
    1: "membungkuk",
    2: "condong_kiri",
    3: "condong_kanan"
}


# ==================================================
# 2. LOAD DAN VALIDASI MODEL
# ==================================================

def load_model():

    if sklearn.__version__ != "1.6.1":

        raise RuntimeError(
            "Versi scikit-learn tidak sesuai"
        )

    if not MODEL_PATH.is_file():

        raise FileNotFoundError(
            f"Model tidak ditemukan: {MODEL_PATH}"
        )

    actual_hash = hashlib.sha256(
        MODEL_PATH.read_bytes()
    ).hexdigest()

    if actual_hash != EXPECTED_HASH:

        raise RuntimeError(
            "SHA256 model tidak sesuai"
        )

    with warnings.catch_warnings():

        warnings.simplefilter(
            "error",
            InconsistentVersionWarning
        )

        pipeline = joblib.load(MODEL_PATH)

    if not isinstance(pipeline, Pipeline):

        raise RuntimeError(
            "Pipeline tidak valid"
        )

    if len(pipeline.steps) != 2:

        raise RuntimeError(
            "Jumlah tahap pipeline tidak sesuai"
        )

    scaler = pipeline.steps[0][1]

    classifier = pipeline.steps[1][1]

    if not isinstance(scaler, StandardScaler):

        raise RuntimeError(
            "Scaler tidak sesuai"
        )

    if not isinstance(classifier, SVC):

        raise RuntimeError(
            "Classifier tidak sesuai"
        )

    if pipeline.n_features_in_ != 3:

        raise RuntimeError(
            "Jumlah fitur tidak sesuai"
        )

    if list(pipeline.classes_) != [0, 1, 2, 3]:

        raise RuntimeError(
            "Pemetaan kelas tidak sesuai"
        )

    if (
        classifier.kernel != "rbf"
        or classifier.C != 100
        or classifier.gamma != 0.1
    ):

        raise RuntimeError(
            "Hyperparameter model tidak sesuai"
        )

    if hasattr(pipeline, "feature_names_in_"):

        if list(
            pipeline.feature_names_in_
        ) != FEATURE_NAMES:

            raise RuntimeError(
                "Urutan fitur tidak sesuai"
            )

    print(
        "Classification model loaded successfully"
    )

    print("Model version:", MODEL_VERSION)

    return pipeline


# Model dimuat satu kali per proses backend

model = load_model()


# ==================================================
# 3. HEALTH CHECK CLASSIFICATION
# ==================================================

def get_classification_health():

    return {

        "status": "ready",

        "service": "PostureCare Classification API",

        "algorithm": "SVC",

        "model_version": MODEL_VERSION,

        "model_loaded": True,

        "features": FEATURE_NAMES,

        "classes": CLASS_MAPPING

    }


# ==================================================
# 4. PREDIKSI POSTUR
# ==================================================

def predict_posture(features: dict):

    values = np.array(

        [[
            features[name]
            for name in FEATURE_NAMES
        ]],

        dtype=np.float64

    )

    if not np.isfinite(values).all():

        raise ValueError(
            "Fitur tidak valid"
        )

    if hasattr(model, "feature_names_in_"):

        model_input = pd.DataFrame(

            values,

            columns=FEATURE_NAMES

        )

    else:

        model_input = values

    prediction = int(
        model.predict(model_input)[0]
    )

    return {

        "status": "success",

        "prediction": prediction,

        "posture": CLASS_MAPPING[prediction],

        "model_version": MODEL_VERSION

    }
