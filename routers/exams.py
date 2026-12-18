from fastapi import APIRouter
from schemas.exam import ExamSheet, ExamStartRequest, AnswerSubmitRequest
from services import exam_service
from core.deps import StudyGraph, DocumentRepo, ExamRepo
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api/exams", tags=["exams"])

# Nginx => FastAPI yield 로 데이터를 순차적으로 전송 => Nginx 가 데이터를 버퍼에 모았다가 전달할 수 있음
SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


def _sse_response(events) -> StreamingResponse:
    return StreamingResponse(events, media_type="text/events-stream")


@router.post("", response_model=ExamSheet)
def start_exam(body: ExamStartRequest, graph: StudyGraph, docs: DocumentRepo, exams: ExamRepo):
    return exam_service.start_exam(graph=graph, topic=body.topic, limit=body.limit, docs=docs, exams=exams, document_id=body.document_id)


@router.get("/{exam_id}")
def get_exam(graph: StudyGraph, exam_id: str, exams: ExamRepo):
    return exam_service.get_exam(graph=graph, exam_id=exam_id, exams=exams)


@router.post("/{exam_id}/answers")
def submit_answers(graph: StudyGraph, exam_id: str, body: AnswerSubmitRequest, exams: ExamRepo):
    return exam_service.submit_answers(graph=graph, exam_id=exam_id, answers=body.answers, exams=exams)


@router.post("/{exam_id}/retry")
def retry_exam(graph: StudyGraph, exam_id: str, exams: ExamRepo):
    return exam_service.retry_exam(exam_id=exam_id, graph=graph, exams=exams)


@router.post("/stream")
def start_exam_stream(body: ExamStartRequest, graph: StudyGraph, exams: ExamRepo):
    return _sse_response(exam_service.stream_start(graph=graph, topic=body.topic, limit=body.limit, exams=exams, document_id=body.document_id))


@router.post("/{exam_id}/retry/stream")
def retry_exam_stream(graph: StudyGraph, exam_id: str):
    return _sse_response(exam_service.stream_retry(exam_id=exam_id, graph=graph))