
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    status,
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.schemas.ai_recommendation import AIRecommendationResponse

from app.services.monitoring_service import SessionNotFoundError
from app.services.result_service import SessionNotEndedError

from app.services.ai_recommendation_service import (
    get_or_create_recommendation,
    InsufficientPostureDataError,
)

from app.services.gemini_service import (
    GeminiConfigurationError,
    GeminiGenerationError,
    GeminiRateLimitError,
    GeminiTimeoutError,
)


router = APIRouter(
    prefix="/sessions",
    tags=["AI Recommendations"],
)


@router.post(
    "/{session_id}/recommendation",
    response_model=AIRecommendationResponse,
    status_code=status.HTTP_200_OK,
)
def create_recommendation(
    session_id: int,
    device_id: UUID = Header(..., alias="X-Device-ID"),
    db: Session = Depends(get_db),
):
    try:
        return get_or_create_recommendation(
            db=db,
            session_id=session_id,
            device_id=device_id,
        )

    except SessionNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Monitoring session not found",
        )

    except SessionNotEndedError:
        raise HTTPException(
            status_code=409,
            detail="Monitoring session has not ended",
        )

    except InsufficientPostureDataError:
        raise HTTPException(
            status_code=422,
            detail="Insufficient posture data",
        )

    except GeminiConfigurationError:
        raise HTTPException(
            status_code=503,
            detail="AI recommendation service is unavailable",
        )

    except GeminiRateLimitError:
        raise HTTPException(
            status_code=429,
            detail="AI recommendation rate limit exceeded",
        )

    except GeminiTimeoutError:
        raise HTTPException(
            status_code=504,
            detail="AI recommendation request timed out",
        )

    except GeminiGenerationError:
        raise HTTPException(
            status_code=502,
            detail="Failed to generate AI recommendation",
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to save AI recommendation",
        )
