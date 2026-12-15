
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
    MonitoringSessionCreate,
    MonitoringSessionEnd,
    MonitoringSessionResponse,
)
from app.services.monitoring_service import (
    create_monitoring_session,
    end_monitoring_session,
    SessionNotFoundError,
    SessionAlreadyEndedError,
    InvalidPostureDurationError,
)


router = APIRouter(
    prefix="/sessions",
    tags=["Monitoring Sessions"],
)


@router.post(
    "",
    response_model=MonitoringSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_monitoring(
    data: MonitoringSessionCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_monitoring_session(db, data)

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to create monitoring session",
        )


@router.patch(
    "/{session_id}/end",
    response_model=MonitoringSessionResponse,
    status_code=status.HTTP_200_OK,
)
def end_monitoring(
    session_id: int,
    data: MonitoringSessionEnd,
    device_id: UUID = Header(..., alias="X-Device-ID"),
    db: Session = Depends(get_db),
):
    try:
        return end_monitoring_session(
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

    except InvalidPostureDurationError:
        raise HTTPException(
            status_code=422,
            detail="Total posture duration exceeds monitoring duration",
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to end monitoring session",
        )
