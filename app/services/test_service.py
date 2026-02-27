import logging
import uuid
from collections import defaultdict

from redis import Redis
from rq import Queue
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import crud
from app.config import get_settings
from app.database import SessionLocal
from app.llm.groq_client import GroqClient
from app.models import DifficultyEnum, QuestionTypeEnum, TestStatusEnum

logger = logging.getLogger(__name__)


class RateLimitExceededError(Exception):
    pass


class TestService:
    def __init__(self, db: Session, redis_client: Redis) -> None:
        self.db = db
        self.redis = redis_client
        self.settings = get_settings()

    def create_test_and_enqueue(self, user_id: uuid.UUID, difficulty: DifficultyEnum) -> uuid.UUID:
        self._check_rate_limit(user_id)
        try:
            crud.get_or_create_user(self.db, user_id)
            test = crud.create_test(self.db, user_id, difficulty)
            self.db.commit()
        except SQLAlchemyError as exc:
            self.db.rollback()
            logger.exception('Failed to create test: %s', exc)
            raise

        queue = Queue('default', connection=self.redis)
        queue.enqueue(generate_test_questions_job, str(test.id), difficulty.value)
        return test.id

    def _check_rate_limit(self, user_id: uuid.UUID) -> None:
        key = f'rate-limit:generate-test:{user_id}'
        limit = self.settings.rate_limit_generate_per_minute
        try:
            count = self.redis.incr(key)
            if count == 1:
                self.redis.expire(key, 60)
            if count > limit:
                raise RateLimitExceededError('Rate limit exceeded for generate-test')
        except RateLimitExceededError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning('Redis rate limiter unavailable, allowing request: %s', exc)


def generate_test_questions_job(test_id: str, difficulty: str) -> None:
    db = SessionLocal()
    try:
        test_uuid = uuid.UUID(test_id)
        test = crud.get_test(db, test_uuid)
        if not test:
            logger.error('Test not found for background generation: %s', test_id)
            return

        llm_client = GroqClient()
        llm_payload = llm_client.generate_questions(difficulty=difficulty)

        questions_payload: list[dict] = []
        for topic_item in llm_payload.topics:
            for question in topic_item.questions:
                questions_payload.append(
                    {
                        'topic': topic_item.topic,
                        'type': QuestionTypeEnum(question.type),
                        'question_text': question.question,
                        'options': question.options,
                        'correct_answer': question.correct_answer,
                    }
                )

        if len(questions_payload) != 30:
            raise ValueError('Generated question count must be exactly 30')

        topic_distribution = defaultdict(int)
        for q in questions_payload:
            topic_distribution[q['topic']] += 1
        if any(count != 6 for count in topic_distribution.values()):
            raise ValueError('Each topic must contain exactly 6 questions')

        crud.create_questions(db, test_uuid, DifficultyEnum(difficulty), questions_payload)
        test.status = TestStatusEnum.completed
        db.commit()
        logger.info('Successfully generated questions for test %s', test_id)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception('Question generation failed for %s: %s', test_id, exc)
        test = crud.get_test(db, uuid.UUID(test_id))
        if test:
            test.status = TestStatusEnum.failed
            db.commit()
    finally:
        db.close()
