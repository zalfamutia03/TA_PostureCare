
import logging

from fastapi import APIRouter, HTTPException

from app.schemas.classification import (
    PostureInput,
    PostureOutput
)

from app.services.classification_service import (
    get_classification_health,
    predict_posture
)


logger = logging.getLogger(__name__)


# ==================================================
# 1. KONFIGURASI ROUTER
# ==================================================

router = APIRouter(

    prefix="/classification",

    tags=["Classification"]

)


# ==================================================
# 2. HEALTH CHECK
# ==================================================

@router.get("/health")
def classification_health():

    return get_classification_health()


# ==================================================
# 3. ENDPOINT PREDIKSI
# ==================================================

@router.post(

    "/predict",

    response_model=PostureOutput

)
def classify_posture(payload: PostureInput):

    try:

        return predict_posture(
            payload.model_dump()
        )

    except Exception as exc:

        logger.exception(
            "Classification prediction failed"
        )

        raise HTTPException(

            status_code=500,

            detail="Classification prediction failed"

        ) from exc
