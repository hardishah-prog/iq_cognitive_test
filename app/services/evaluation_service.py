import uuid

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import crud
from app.models import Answer, TestStatusEnum
from app.schemas import SubmitTestRequest, SubmitTestResponse


class EvaluationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def submit_test(self, payload: SubmitTestRequest) -> SubmitTestResponse:
        test = crud.get_test(self.db, payload.test_id)
        if not test or test.user_id != payload.user_id:
            raise ValueError('Test not found for user')
        if test.status != TestStatusEnum.completed:
            raise ValueError('Test is not completed yet')

        questions = {q.id: q for q in crud.list_questions_for_test(self.db, payload.test_id)}
        if not questions:
            raise ValueError('No questions found for test')

        answer_rows: list[Answer] = []
        correct_count = 0
        submitted_ids: set[uuid.UUID] = set()

        for answer in payload.answers:
            if answer.question_id in submitted_ids:
                raise ValueError(f'Duplicate answer for question {answer.question_id}')
            submitted_ids.add(answer.question_id)

            question = questions.get(answer.question_id)
            if not question:
                raise ValueError(f'Question {answer.question_id} does not belong to test')

            is_correct = answer.answer.strip().lower() == question.correct_answer.strip().lower()
            if is_correct:
                correct_count += 1

            answer_rows.append(
                Answer(
                    test_id=payload.test_id,
                    question_id=answer.question_id,
                    user_answer=answer.answer,
                    is_correct=is_correct,
                )
            )

        wrong_count = len(payload.answers) - correct_count
        total_score = correct_count

        try:
            crud.create_answers(self.db, answer_rows)
            result = crud.upsert_result(
                self.db,
                test_id=payload.test_id,
                total_score=total_score,
                correct_count=correct_count,
                wrong_count=wrong_count,
            )
            self.db.commit()
            return SubmitTestResponse(
                test_id=result.test_id,
                total_score=result.total_score,
                correct_count=result.correct_count,
                wrong_count=result.wrong_count,
            )
        except SQLAlchemyError:
            self.db.rollback()
            raise
