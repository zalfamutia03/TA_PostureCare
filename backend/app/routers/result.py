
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

from app.schemas.monitoring_result import (
    MonitoringResultResponse,
)

from app.services.monitoring_service import (
    SessionNotFoundError,
)

from app.services.result_service import (
    get_monitoring_result,
    SessionNotEndedError,
)


router = APIRouter(
    prefix="/sessions",
    tags=["Monitoring Results"],
)


@router.get(
    "/{session_id}/results",
    response_model=MonitoringResultResponse,
    status_code=status.HTTP_200_OK,
)
def get_result(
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
            detail="Failed to retrieve monitoring result",
        )
