
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
    status,
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db

from app.schemas.monitoring_history import (
    MonitoringHistoryResponse,
)

from app.schemas.monitoring_result import (
    MonitoringResultResponse,
)

from app.services.history_service import (
    get_monitoring_history,
)

from app.services.result_service import (
    get_monitoring_result,
    SessionNotEndedError,
)

from app.services.monitoring_service import (
    SessionNotFoundError,
)


router = APIRouter(
    prefix="/sessions",
    tags=["Monitoring History"],
)


@router.get(
    "",
    response_model=MonitoringHistoryResponse,
    status_code=status.HTTP_200_OK,
)
def get_history(
    device_id: UUID = Header(..., alias="X-Device-ID"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=8, ge=1, le=100),
    db: Session = Depends(get_db),
):
    try:
        return get_monitoring_history(
            db=db,
            device_id=device_id,
            page=page,
            page_size=page_size,
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve monitoring history",
        )


@router.get(
    "/{session_id}",
    response_model=MonitoringResultResponse,
    status_code=status.HTTP_200_OK,
)
def get_history_detail(
    session_id: int,
    device_id: UUID = Header(..., alias="X-Device-ID"),
    db: Session = Depends(get_db),
):
    try:
        return get_monitoring_result(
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

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve monitoring detail",
        )
