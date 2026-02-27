import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DifficultyEnum(str, enum.Enum):
    easy = 'easy'
    medium = 'medium'
    hard = 'hard'


class TestStatusEnum(str, enum.Enum):
    pending = 'pending'
    completed = 'completed'
    failed = 'failed'


class QuestionTypeEnum(str, enum.Enum):
    mcq = 'mcq'
    fill_blank = 'fill_blank'
    short = 'short'


difficulty_db_enum = Enum(DifficultyEnum, name='difficulty_enum')
test_status_db_enum = Enum(TestStatusEnum, name='test_status_enum')
question_type_db_enum = Enum(QuestionTypeEnum, name='question_type_enum')


class User(Base):
    __tablename__ = 'users'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    tests: Mapped[list['Test']] = relationship(back_populates='user')


class Test(Base):
    __tablename__ = 'tests'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    difficulty: Mapped[DifficultyEnum] = mapped_column(difficulty_db_enum, nullable=False)
    status: Mapped[TestStatusEnum] = mapped_column(test_status_db_enum, nullable=False, default=TestStatusEnum.pending)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped['User'] = relationship(back_populates='tests')
    questions: Mapped[list['Question']] = relationship(back_populates='test', cascade='all, delete-orphan')
    answers: Mapped[list['Answer']] = relationship(back_populates='test', cascade='all, delete-orphan')
    result: Mapped['Result'] = relationship(back_populates='test', uselist=False, cascade='all, delete-orphan')


class Question(Base):
    __tablename__ = 'questions'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tests.id', ondelete='CASCADE'), nullable=False)
    topic: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[QuestionTypeEnum] = mapped_column(question_type_db_enum, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[DifficultyEnum] = mapped_column(difficulty_db_enum, nullable=False)

    test: Mapped['Test'] = relationship(back_populates='questions')


class Answer(Base):
    __tablename__ = 'answers'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tests.id', ondelete='CASCADE'), nullable=False)
    question_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('questions.id', ondelete='CASCADE'), nullable=False)
    user_answer: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    test: Mapped['Test'] = relationship(back_populates='answers')


class Result(Base):
    __tablename__ = 'results'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tests.id', ondelete='CASCADE'), nullable=False, unique=True)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    wrong_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    test: Mapped['Test'] = relationship(back_populates='result')
