from fastapi import APIRouter, File, UploadFile, status
from services import document_service
from core.deps import StudyGraph, DocumentRepo, ExamRepo, ChunkRepo
from schemas.document import DocumentOut

router = APIRouter(prefix="/api/documents", tags=["documents"])


# 자료 업로드
@router.post("", status_code=status.HTTP_201_CREATED, response_model=DocumentOut)
def upload_document(docs: DocumentRepo, chunks: ChunkRepo, file: UploadFile=File(...)):
    # 업로드 용량
    data = file.file.read(document_service.MAX_BYTES + 1)
    return document_service.upload(filename=file.filename, data=data, docs=docs, chunks=chunks)


# 업로드된 문서 정보 가져오기
@router.get("", response_model=list[DocumentOut])
def list_documents(docs: DocumentRepo):
    return document_service.list_document(docs)


# 업로드 문서 제거
@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, docs: DocumentRepo, chunks: ChunkRepo):
    document_service.delete(document_id=document_id, docs=docs, chunks=chunks)