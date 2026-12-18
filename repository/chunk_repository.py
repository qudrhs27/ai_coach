from sqlalchemy.orm import sessionmaker
from repository.model.document import CoachChunk, CoachDocument
from langchain_core.documents import Document
from sqlalchemy import select

VECTOR_TABLE = "COACH_CHUNK_VECTORS"

def _vector_id(document_id: int, chunk_id: int) -> str:
    return f"{document_id}:{chunk_id}"


def _to_document(row: CoachDocument) -> Document:
    return Document(
        page_content=row.content, 
        metadata={
        "document_id": row.document_id,
        "chunk_id": row.chunk_id,
        "section": row.section,
        "pages": row.pages or None,
    })


class ChunkRepository:
    # 생성자
    def __init__(self, session_factory: sessionmaker, vector_store):
        self._session = session_factory
        self._vectors = vector_store

    def add(self, document_id: int, chunks: list[Document]) -> None:
        """청크 문서 등록"""
        # metadata
        for d in chunks:
            d.metadata["document_id"] = document_id

        ids = [_vector_id(document_id, d.metadata["chunk_id"]) for d in chunks]
        self._vectors.add_documents(chunks, ids=ids)

        with self._session() as db:
            db.add_all(
                CoachChunk(
                    document_id=document_id,
                    chunk_id=d.metadata["chunk_id"],
                    pages=d.metadata["pages"],
                    section=d.metadata["section"],
                    content=d.page_content,
                ) for d in chunks
            )
            db.commit()


    def delete(self, document_id: int):
        """벡터만 제거, 테이블 내용은 cascade"""
        ids = [
            _vector_id(document_id, d.metadata["chunk_id"]) 
            for d in self.chunks(document_id)
        ]

        if ids:
            self._vectors.delete(ids)


    # ------- 그래프가 사용 -------

    def chunks(self, document_id: int) -> list[Document]:
        """문서번호와 일치하는 모든 청크 일치"""
        with self._session() as db:
            rows = db.scalars(
                select(CoachChunk)
                .where(document_id == CoachChunk.document_id)
                .order_by(CoachChunk.chunk_id)
            ).all()  
            return [_to_document(r) for r in rows]


    def get(self, chunk_id: int, document_id: int) -> Document | None:
        """chunk_id와 일치하는 청크 한개 찾기"""
        with self._session() as db:
            row = db.scalar(
                select(CoachChunk)
                .where(chunk_id == CoachChunk.chunk_id, document_id == CoachChunk.document_id)
            )
            return _to_document(row) if row else None
        

    def search(self, document_id: int, query: str, k: int) -> list[tuple[Document, float]]:
        """유사도가 높은 순으로
        OracleVS : 거리(작을수록 가까움)
        코사인유사도 = 1 - 거리
        """
        results = self._vectors.similarity_search_with_score(query, k, filter={"document_id": document_id})
        return [(doc, 1 - distance) for doc, distance in results]