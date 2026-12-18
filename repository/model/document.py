from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Identity, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from repository.database import Base

# 문서 저장
class CoachDocument(Base):
    __tablename__ = 'coach_documents'

    # id, filename, status, chunk_count, sections, fail_reason, created_at, 관계 설정
    id: Mapped[int] = mapped_column(Identity(start=1, increment=1), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='processing')
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sections: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    fail_reason: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    # 자료 제거 시 조각도 함께 제거
    chunks: Mapped[list['CoachChunk']] = relationship(back_populates='document', cascade='all, delete-orphan', passive_deletes=True)



# 조각 저장
class CoachChunk(Base):
    __tablename__ = 'coach_chunks'
    __table_args__ = (UniqueConstraint("document_id", "chunk_id", name="uq_coach_chunk"),)

    # id, document_id, chunk_id, section, content, 관계
    id: Mapped[int] = mapped_column(Identity(start=1, increment=1), primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("coach_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_id: Mapped[int] = mapped_column(Integer, nullable=False)
    section: Mapped[Optional[str]] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    pages: Mapped[str] = mapped_column(String(50), nullable=False)
    
    document: Mapped['CoachDocument'] = relationship(back_populates="chunks")