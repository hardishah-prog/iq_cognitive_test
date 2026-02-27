from fastapi import APIRouter, Depends
from redis import Redis
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.schemas import HealthResponse

router = APIRouter(tags=['health'])


def get_redis() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)


@router.get('/health', response_model=HealthResponse)
def health_check(db: Session = Depends(get_db), redis_client: Redis = Depends(get_redis)) -> HealthResponse:
    db_ok = False
    redis_ok = False

    try:
        db.execute(text('SELECT 1'))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False

    try:
        redis_client.ping()
        redis_ok = True
    except Exception:  # noqa: BLE001
        redis_ok = False

    status_value = 'ok' if db_ok and redis_ok else 'degraded'
    return HealthResponse(status=status_value, database=db_ok, redis=redis_ok)
