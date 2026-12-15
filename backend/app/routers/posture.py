
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db

from app.schemas import (
    PostureSummaryCreate,
    PostureSummaryResponse,
)

from app.services.monitoring_service import (
    SessionNotFoundError,
    SessionAlreadyEndedError,
)

from app.services.posture_service import (
    save_posture_summaries,
    DuplicatePostureError,
)


router = APIRouter(
    prefix="/sessions",
    tags=["Posture Summaries"],
)


@router.put(
    "/{session_id}/postures",
    response_model=list[PostureSummaryResponse],
    status_code=status.HTTP_200_OK,
)
def update_posture_summaries(
    session_id: int,
    data: list[PostureSummaryCreate],
    device_id: UUID = Header(..., alias="X-Device-ID"),
    db: Session = Depends(get_db),
):
    try:
        return save_posture_summaries(
            db=db,
            session_id=session_id,
            device_id=device_id,
            data=data,
        )

    except SessionNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Monitoring session not found",
        )

    except SessionAlreadyEndedError:
        raise HTTPException(
            status_code=409,
            detail="Monitoring session has already ended",
        )

    except DuplicatePostureError:
        raise HTTPException(
            status_code=422,
            detail="Duplicate posture categories",
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to save posture summaries",
        )
