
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

from app.schemas import (
    WarningSummaryCreate,
    WarningSummaryResponse,
)

from app.services.monitoring_service import (
    SessionNotFoundError,
    SessionAlreadyEndedError,
)

from app.services.warning_service import (
    save_warning_summaries,
    DuplicateWarningError,
)


router = APIRouter(
    prefix="/sessions",
    tags=["Warning Summaries"],
)


@router.put(
    "/{session_id}/warnings",
    response_model=list[WarningSummaryResponse],
    status_code=status.HTTP_200_OK,
)
def update_warning_summaries(
    session_id: int,
    data: list[WarningSummaryCreate],
    device_id: UUID = Header(..., alias="X-Device-ID"),
    db: Session = Depends(get_db),
):
    try:
        return save_warning_summaries(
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

    except DuplicateWarningError:
        raise HTTPException(
            status_code=422,
            detail="Duplicate warning categories",
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to save warning summaries",
        )
