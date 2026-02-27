import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from redis import Redis
from sqlalchemy.orm import Session

from app import crud
from app.config import get_settings
from app.database import get_db
from app.models import TestStatusEnum
from app.schemas import (
    GenerateTestRequest,
    GenerateTestResponse,
    SubmitTestRequest,
    SubmitTestResponse,
    TestDetailsResponse,
)
from app.services.evaluation_service import EvaluationService
from app.services.test_service import RateLimitExceededError, TestService

logger = logging.getLogger(__name__)

router = APIRouter(tags=['tests'])


def get_redis() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)


@router.post('/generate-test', response_model=GenerateTestResponse, status_code=status.HTTP_202_ACCEPTED)
def generate_test(
    payload: GenerateTestRequest,
    db: Session = Depends(get_db),
    redis_client: Redis = Depends(get_redis),
) -> GenerateTestResponse:
    service = TestService(db, redis_client)
    try:
        test_id = service.create_test_and_enqueue(payload.user_id, payload.difficulty)
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception('Failed to generate test: %s', exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Unable to create test') from exc

    return GenerateTestResponse(test_id=test_id, status=TestStatusEnum.pending)


@router.get('/test/{test_id}', response_model=TestDetailsResponse)
def get_test(test_id: uuid.UUID, db: Session = Depends(get_db)) -> TestDetailsResponse:
    test = crud.get_test(db, test_id)
    if not test:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Test not found')
    if test.status != TestStatusEnum.completed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f'Test status is {test.status.value}')

    questions = crud.list_questions_for_test(db, test_id)
    return TestDetailsResponse(
        test_id=test.id,
        difficulty=test.difficulty,
        status=test.status,
        questions=questions,
    )


@router.post('/submit-test', response_model=SubmitTestResponse)
def submit_test(payload: SubmitTestRequest, db: Session = Depends(get_db)) -> SubmitTestResponse:
    service = EvaluationService(db)
    try:
        return service.submit_test(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception('Failed to submit test: %s', exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Unable to evaluate test') from exc
