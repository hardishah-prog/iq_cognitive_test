import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import DifficultyEnum, QuestionTypeEnum, TestStatusEnum


class GenerateTestRequest(BaseModel):
    user_id: uuid.UUID
    difficulty: DifficultyEnum


class GenerateTestResponse(BaseModel):
    test_id: uuid.UUID
    status: TestStatusEnum


class QuestionPublic(BaseModel):
    id: uuid.UUID
    topic: str
    type: QuestionTypeEnum
    question_text: str
    options: list[str] | None = None

    model_config = ConfigDict(from_attributes=True)


class TestDetailsResponse(BaseModel):
    test_id: uuid.UUID
    difficulty: DifficultyEnum
    status: TestStatusEnum
    questions: list[QuestionPublic]


class AnswerInput(BaseModel):
    question_id: uuid.UUID
    answer: str = Field(..., min_length=1)


class SubmitTestRequest(BaseModel):
    user_id: uuid.UUID
    test_id: uuid.UUID
    answers: list[AnswerInput]


class SubmitTestResponse(BaseModel):
    test_id: uuid.UUID
    total_score: int
    correct_count: int
    wrong_count: int


class HealthResponse(BaseModel):
    status: Literal['ok', 'degraded']
    database: bool
    redis: bool


class LLMQuestion(BaseModel):
    type: QuestionTypeEnum
    question: str = Field(..., min_length=1)
    options: list[str] | None = None
    correct_answer: str = Field(..., min_length=1)

    @field_validator('options')
    @classmethod
    def validate_mcq_options(cls, value: list[str] | None, info):
        if info.data.get('type') == QuestionTypeEnum.mcq:
            if not value or len(value) != 4:
                raise ValueError('MCQ questions must have exactly 4 options')
        return value


class LLMTopic(BaseModel):
    topic: str
    questions: list[LLMQuestion]


class LLMResponse(BaseModel):
    topics: list[LLMTopic]
