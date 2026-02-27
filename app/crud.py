import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Answer, DifficultyEnum, Question, Result, Test, TestStatusEnum, User


def get_or_create_user(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user:
        return user
    user = User(id=user_id)
    db.add(user)
    db.flush()
    return user


def create_test(db: Session, user_id: uuid.UUID, difficulty: DifficultyEnum) -> Test:
    test = Test(user_id=user_id, difficulty=difficulty, status=TestStatusEnum.pending)
    db.add(test)
    db.flush()
    return test


def get_test(db: Session, test_id: uuid.UUID) -> Test | None:
    return db.get(Test, test_id)


def create_questions(db: Session, test_id: uuid.UUID, difficulty: DifficultyEnum, questions_payload: list[dict]) -> None:
    for item in questions_payload:
        db.add(
            Question(
                test_id=test_id,
                topic=item['topic'],
                type=item['type'],
                question_text=item['question_text'],
                options=item.get('options'),
                correct_answer=item['correct_answer'],
                difficulty=difficulty,
            )
        )
    db.flush()


def list_questions_for_test(db: Session, test_id: uuid.UUID) -> list[Question]:
    stmt = select(Question).where(Question.test_id == test_id)
    return list(db.scalars(stmt).all())


def create_answers(db: Session, answers: list[Answer]) -> None:
    db.add_all(answers)
    db.flush()


def upsert_result(db: Session, test_id: uuid.UUID, total_score: int, correct_count: int, wrong_count: int) -> Result:
    stmt = select(Result).where(Result.test_id == test_id)
    result = db.scalars(stmt).first()
    if result:
        result.total_score = total_score
        result.correct_count = correct_count
        result.wrong_count = wrong_count
    else:
        result = Result(
            test_id=test_id,
            total_score=total_score,
            correct_count=correct_count,
            wrong_count=wrong_count,
        )
        db.add(result)
    db.flush()
    return result
