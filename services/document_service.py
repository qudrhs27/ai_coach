from schemas.exam import ExamSheet, QuestionPublic, ExamResult, ResultItem, ExamStatus
from langgraph.graph.state import CompiledStateGraph
from uuid import uuid4
from core.exceptions import AppError, ConflictError, InvalidRequestError, NotFoundError
import json
from repository.chunk_repository import ChunkRepository
from repository.document_repository import DocumentRecord, DocumentRepository
from langchain_core.documents import Document
import logging
from pypdf import PdfReader
import io, os, re
from graphs.coach.ingest import build_chunks

logger = logging.getLogger(__name__)

# 허용할 파일 포맷
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
# 업로드 용량 10MB
MAX_BYTES = 10 * 1024 * 1024
MIN_CHARS = 200
# 한글 비율
MIN_HANGUL_RATIO = 0.2


class UnreadableError(Exception):
    """자료에서 사용할 텍스트를 얻지 못함"""


# 텍스트 추출
def _read_pdf(data: bytes) -> list[Document]:
    """pdf용"""
    reader = PdfReader(io.BytesIO(data))
    try:
        labels = reader.page_labels
    except Exception:
        labels = [str(i + 1) for i in range(len(reader.pages))]
    return [
        Document(
            page_content=page.extract_text() or "", metadata={"page_label": labels[i]}
        ) for i, page in enumerate(reader.pages)
    ]


def _read_text(data: bytes) -> list[Document]:
    """text용"""
    for encoding in ("utf-8-sig", "cp949"):
        try:
            return [
                Document(
                    page_content=data.decode(encoding), metadata={"page_label": ""}
                )
            ]
        except UnicodeDecodeError:
            continue
    raise UnreadableError("텍스트 인코딩을 읽을 수 없습니다. utf-8로 저장해 주세요.")


def _check_quality(pages: list[Document]) -> None:
    """글자가 꺠진 pdf, 스캔본"""
    text = "".join(p.page_content for p in pages)
    if len(text.strip()) < MIN_CHARS:
        raise UnreadableError("자료에서 텍스트를 찾지 못했습니다. 스캔한 이미지 PDF는 지원하지 않습니다.")
    hangul = len(re.findall(r"[가-힣]", text))
    if hangul / len(text) < MIN_HANGUL_RATIO:
        raise UnreadableError("글자를 읽을 수 없는 자료입니다. 글자가 꺠진 pdf 이거나 한국어 자료가 아닙니다.")


def _ingest(record: DocumentRecord, data: bytes, ext: str, docs: DocumentRepository, chunks: ChunkRepository) -> DocumentRecord:
    """추출에서 임베딩까지. 실패시 상태를 failed로 남기고 422 리턴"""
    try:
        pages = _read_pdf(data) if ext == ".pdf" else _read_text(data)
        _check_quality(pages)
        parts = build_chunks(pages)
        if not parts:
            raise UnreadableError("문제를 낼 만한 내용이 없습니다.")
        chunks.add(record.id, parts)
    except UnreadableError as e:
        record.status, record.fail_reason = "failed", str(e)
        docs.update(record)
        raise InvalidRequestError(e)
    except Exception:
        logger.exception("자료 처리 실패 : document_id=%s", record.id)
        record.status, record.fail_reason = (
            "failed",
            "자료를 처리하는 중 오류가 발생했습니다.",
        )
        docs.update(record)

    record.status = "ready"
    record.chunk_count = len(parts)
    record.sections = list(dict.fromkeys(p.metadata["section"] for p in parts if p.metadata["section"]))
    docs.update(record)
    return record



# CRUD
def delete(document_id: int, docs: DocumentRepository, chunks: ChunkRepository) -> None:
    if docs.get(document_id) is None:
        raise NotFoundError("자료를 찾을 수 없습니다.")
    chunks.delete(document_id)
    docs.delete(document_id)


def list_document(docs: DocumentRepository) -> list[DocumentRecord]:
    return docs.list()


def get_ready(document_id: int, docs: DocumentRepository) -> DocumentRecord:
    record = docs.get(document_id)

    if record is None:
        raise NotFoundError("자료를 찾을 수 없습니다.")
    if record.status != "ready":
        raise ConflictError("처리가 끝나지 않았거나 처리에 실패한 자료입니다.")

    return record


# 등록
def upload(filename: str, data: bytes, docs: DocumentRepository, chunks: ChunkRepository) -> DocumentRecord:

    # 경로는 빼고 이름만
    filename = os.path.basename((filename or "").replace("\\", "/"))[:255]
    # 확장자 추출
    ext = os.path.splitext(filename)[1].lower()
    # 업로드 가능 파일인가? / 업로드 용량
    if ext not in ALLOWED_EXTENSIONS:
        raise InvalidRequestError("PDF, TXT, MD 파일만 올릴 수 있습니다.")
    if len(data) > MAX_BYTES:
        raise InvalidRequestError(f"파일은 {MAX_BYTES // 1024 // 1024}MB 이하만 올릴 수 있습니다.")
    
    record = docs.create(filename)
    return _ingest(record, data, ext, docs, chunks)


def register_path(path: str, docs: DocumentRepository, chunks: ChunkRepository) -> DocumentRecord:
    with open(path, "rb") as f:
        return upload(os.path.basename(path), f.read(), docs, chunks)
