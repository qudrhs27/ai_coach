from sqlalchemy.orm import sessionmaker
from repository.model.document import CoachChunk, CoachDocument
from langchain_core.documents import Document
from sqlalchemy import select
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class DocumentRecord:
    id: int
    filename: str
    status: str = "processing"
    chunk_count: int = 0
    sections: list[str] = field(default_factory=list)
    fail_reason: str | None = None
    created_at: datetime = field(default_factory=datetime.now)


def _to_record(row: CoachDocument) -> DocumentRecord:
    return DocumentRecord(
        id=row.id,
        filename=row.filename,
        status=row.status,
        chunk_count=row.chunk_count,
        sections=json.loads(row.sections),
        fail_reason=row.fail_reason,
        created_at=row.created_at,
    )


class DocumentRepository:
    # 생성자
    def __init__(self, session_factory: sessionmaker):
        self._session = session_factory


    def create(self, filename: str) -> DocumentRecord:
        """문서 등록"""
        with self._session() as db:
            row = CoachDocument(filename=filename)
            db.add(row)
            db.commit()
            db.refresh(row)
            return _to_record(row)


    def delete(self, document_id: int):
        """문서 제거"""
        with self._session() as db:
            row = db.get(CoachDocument, document_id)
            if row:
                db.delete(row)
                db.commit()


    def get(self, document_id: int) -> DocumentRecord | None:
        """문서 하나 찾기"""
        with self._session() as db:
            row = db.get(CoachDocument, document_id)
            return _to_record(row) if row else None


    def list(self) -> list[DocumentRecord]:
        """문서 전체 찾기"""
        with self._session() as db:
            rows = db.scalars(
                select(CoachDocument)
                .order_by(CoachDocument.id.desc())).all()

            return [_to_record(row) for row in rows]


    def update(self, record: DocumentRecord) -> None:
        """문서 수정"""
        with self._session() as db:
            row = db.get(CoachDocument, record.id)

            if row is None:
                return

            row.status = record.status
            row.chunk_count = record.chunk_count
            row.sections = json.dumps(record.sections, ensure_ascii=False)
            row.fail_reason = record.fail_reason

            db.commit()
