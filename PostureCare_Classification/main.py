
from pathlib import Path
import hashlib
import warnings

import joblib
import numpy as np
import pandas as pd
import sklearn

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict

from sklearn.exceptions import InconsistentVersionWarning
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from feature_extraction import FEATURE_NAMES


# ==================================================
# 1. KONFIGURASI MODEL
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = (
    BASE_DIR / "models" / "candidate_model_SVC.pkl"
)

MODEL_VERSION = "svc-3features-v1"

EXPECTED_HASH = (
    "619d086fbe3ba3dd1b7159ba1a76799"
    "f96895161806dcf5b393d290646fe18cf"
)

CLASS_MAPPING = {
    0: "tegak",
    1: "membungkuk",
    2: "condong_kiri",
    3: "condong_kanan"
}


# ==================================================
# 2. VALIDASI DAN LOAD MODEL
# ==================================================

if sklearn.__version__ != "1.6.1":
    raise RuntimeError(
        "Versi Scikit-learn tidak sesuai"
    )

if not MODEL_PATH.is_file():
    raise FileNotFoundError(
        f"Model tidak ditemukan: {MODEL_PATH}"
    )

model_hash = hashlib.sha256(
    MODEL_PATH.read_bytes()
).hexdigest()

if model_hash != EXPECTED_HASH:
    raise RuntimeError(
        "Hash model tidak sesuai"
    )

warnings.filterwarnings(
    "error",
    category=InconsistentVersionWarning
)

model = joblib.load(MODEL_PATH)

assert isinstance(model, Pipeline)
assert len(model.steps) == 2

assert isinstance(
    model.steps[0][1],
    StandardScaler
)

classifier = model.steps[-1][1]

assert isinstance(classifier, SVC)

assert model.n_features_in_ == 3

assert classifier.kernel == "rbf"
assert classifier.C == 100
assert classifier.gamma == 0.1

assert np.array_equal(
    classifier.classes_,
    [0, 1, 2, 3]
)

if hasattr(model, "feature_names_in_"):

    assert list(
        model.feature_names_in_
    ) == FEATURE_NAMES

print("Model SVC berhasil dimuat.")
print("Model version:", MODEL_VERSION)


# ==================================================
# 3. INISIALISASI FASTAPI
# ==================================================

app = FastAPI(

    title="PostureCare Classification API",

    description=(
        "Klasifikasi empat kelas postur duduk "
        "menggunakan SVC dan tiga fitur "
        "geometris adaptasi ALIGN."
    ),

    version="1.0.0"

)


# ==================================================
# 4. SCHEMA INPUT
# ==================================================

class PostureInput(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        strict=True
    )

    offset: float = Field(
        ...,
        ge=0,
        description="Offset dalam meter"
    )

    neck_inclination: float = Field(
        ...,
        ge=0,
        le=180,
        description="Sudut leher dalam derajat"
    )

    torso_inclination: float = Field(
        ...,
        ge=0,
        le=180,
        description="Sudut torso dalam derajat"
    )


# ==================================================
# 5. SCHEMA OUTPUT
# ==================================================

class PostureOutput(BaseModel):

    status: str

    prediction: int

    posture: str

    model_version: str


# ==================================================
# 6. HEALTH CHECK
# ==================================================

@app.get("/health")
def health_check():

    return {

        "status": "ready",

        "service": (
            "PostureCare Classification API"
        ),

        "algorithm": "SVC",

        "model_version": MODEL_VERSION,

        "model_loaded": True,

        "features": FEATURE_NAMES,

        "classes": CLASS_MAPPING

    }


# ==================================================
# 7. ENDPOINT PREDIKSI
# ==================================================

@app.post(
    "/predict",
    response_model=PostureOutput
)
def predict_posture(data: PostureInput):

    try:

        values = data.model_dump()

        features = np.array(
            [[
                values[name]
                for name in FEATURE_NAMES
            ]],
            dtype=np.float64
        )

        if not np.isfinite(features).all():

            raise HTTPException(
                status_code=422,
                detail="Fitur tidak valid"
            )

        # StandardScaler sudah terdapat
        # dalam pipeline SVC.

        if hasattr(model, "feature_names_in_"):

            model_input = pd.DataFrame(
                features,
                columns=FEATURE_NAMES
            )

        else:

            model_input = features

        prediction = int(
            model.predict(model_input)[0]
        )

        return PostureOutput(

            status="success",

            prediction=prediction,

            posture=CLASS_MAPPING[prediction],

            model_version=MODEL_VERSION

        )

    except HTTPException:

        raise

    except Exception as error:

        print("Prediction error:", error)

        raise HTTPException(

            status_code=500,

            detail="Proses klasifikasi gagal"

        ) from error
