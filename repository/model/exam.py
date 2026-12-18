from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Identity, Integer, String, Text, UniqueConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from repository.database import Base

# 시험 저장

class CoachExam(Base):
    __tablename__ = 'coach_exams'

    # id, document_id, topic, requested, created_at, rounds
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("coach_documents.id", ondelete="SET NULL"), nullable=True, index=True)
    topic: Mapped[str] = mapped_column(String(50), nullable=True)
    requested: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    rounds: Mapped[list["CoachExamRound"]] = relationship(back_populates="exam", cascade="all, delete-orphan", passive_deletes=True, order_by="CoachExamRound.round_no")




class CoachExamRound(Base):
    __tablename__ = 'coach_exam_rounds'
    __table_args__ = (UniqueConstraint("exam_id", "round_no", name="uq_coach_exam_round"),)

    # id, exam_id, round_no, total, correct, graded_at, 관계
    id: Mapped[int] = mapped_column(Identity(start=1, increment=1), primary_key=True)
    exam_id: Mapped[str] = mapped_column(ForeignKey("coach_exams.id", ondelete="CASCADE"), nullable=False)
    round_no: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    correct: Mapped[int] = mapped_column(Integer, nullable=False)
    graded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # 관계설정 - exam, item
    exam: Mapped["CoachExam"] = relationship(back_populates="rounds")
    items: Mapped["CoachExamItem"] = relationship(back_populates="round_", cascade="all, delete-orphan", passive_deletes=True, order_by="CoachExamItem.question_no")




class CoachExamItem(Base):
    __tablename__ = 'coach_exam_items'

    # id, round_id, question_no, question, your_answer, is_correct, concept, section, pages, explanation
    id: Mapped[int] = mapped_column(Identity(start=1, increment=1), primary_key=True)
    round_id: Mapped[int] = mapped_column(ForeignKey("coach_exam_rounds.id", ondelete="CASCADE"), nullable=False)
    question_no: Mapped[int] = mapped_column(Integer, nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    your_answer: Mapped[Optional[str]] = mapped_column(String(500))
    correct_answer: Mapped[str] = mapped_column(String(500), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    concept: Mapped[str] = mapped_column(String(200), nullable=False)
    section: Mapped[Optional[str]] = mapped_column(String(200))
    pages: Mapped[str] = mapped_column(String(50), nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)

    round_: Mapped["CoachExamRound"] = relationship(back_populates="items")