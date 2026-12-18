from schemas.exam import ExamSheet, QuestionPublic, ExamResult, ResultItem, ExamStatus
from langgraph.graph.state import CompiledStateGraph
from uuid import uuid4
from core.exceptions import AppError, ConflictError, InvalidRequestError, NotFoundError
import json
from repository.document_repository import DocumentRepository
from repository.exam_repository import ExamRepository
from services.document_service import get_ready, delete, list_document, upload

MAX_ROUND = 3 # 본 시험 1회 + 다시풀기 2회

def _config(exam_id: str) -> dict:
    config = {"recursion_limit": 40, 'configurable': {'thread_id': exam_id}}
    return config


def _to_sheet(exam_id: str, state: dict) -> ExamSheet:
    """시험지"""
    return ExamSheet(exam_id=exam_id, 
                     round=state.get('round', 1), 
                     notice=state.get('notice', ''), 
                     questions=[
                         QuestionPublic(
                             no=q['no'],
                             question=q['question'],
                             options=q['options']
                         ) for q in state.get('questions', [])
                     ]
                    )


def _load(graph: CompiledStateGraph, exams: ExamRepository, exam_id: str) -> dict:
    """체크포인터 저장 상태 가져오기"""
    state = graph.get_state(_config(exam_id)).values
    if not state:
        raise NotFoundError('시험을 찾을 수 없습니다.')
    return state


def _public_question(state: dict) -> list[QuestionPublic]:
    """문제 가져오기"""
    return [
        (QuestionPublic(no=q['no'], question=q['question'], options=q['options'])) 
        for q in state.get("questions", [])
    ]


def _can_retry(state: dict) -> bool:
    """재시도 가능 여부 확인"""
    has_wrong = bool(state.get("result", {}).get('wrong_concepts'))
    return has_wrong and state.get('round', 1) < MAX_ROUND


def _check_retry(state: dict) -> None:
    if state.get("phase") != "result":
        raise ConflictError("채점이 끝난 뒤에만 다시 풀 수 있습니다.")
    if not state.get("result").get("wrong_concepts"):
        raise ConflictError("틀린 문제가 없습니다.")
    if state.get("round", 1) >= MAX_ROUND:
        raise ConflictError(f"다시 풀기는 {MAX_ROUND - 1} 번까지 할 수 있습니다.")


def _sse(event: str, data: dict) -> str:
    """servser-sent event"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _stream(graph: CompiledStateGraph, exam_id: str, inputs: dict):
    total = 0
    try:
        for update in graph.stream(inputs, _config(exam_id), stream_mode="updates"):
            for node, value in update.items():
                if node in ("prepare","prepare_retry"):
                    total = value['limit']
                    yield _sse(
                        "prepared", 
                        {
                            "exam_id": exam_id,
                            "round": value['round'],
                            "total": total,
                            "notice": value['notice'],
                        },
                    )
                elif node == "generate_question":
                    yield _sse(
                        "progress",
                        {
                            "done": len(value["questions"]),
                            "total": total
                        },
                    )
        
        state = graph.get_state(_config(exam_id)).values

        yield _sse("sheet", _to_sheet(exam_id, state).model_dump())
    except Exception:
        yield _sse(
            "error",
            {
                "detail": "문제를 만드는 중 오류 발생했습니다. 다시 시도해 주세요."
            }
        )
    

def _to_result(exam_id: str, state: dict) -> ExamResult:
    r = state['result']
    return ExamResult(
        exam_id=exam_id,
        round=state.get('round', 1),
        total=r['total'],
        correct=r['correct'],
        items=[
            ResultItem(**{k:it[k] for k in ResultItem.model_fields}) 
            for it in r['items']
        ],
        wrong_concepts=r['wrong_concepts'],
        can_retry=_can_retry(state)
    )


def start_exam(graph: CompiledStateGraph, docs: DocumentRepository, exams: ExamRepository, document_id: int, topic: str, limit: int) -> ExamSheet:
    """시험시작 : 자료 선택, 문제 생성"""
    get_ready(docs=docs, document_id=document_id)
    exam_id = str(uuid4())
    exams.create(exam_id, document_id, topic, limit)
    state = graph.invoke({'document_id': document_id, 'topic': topic, 'limit': limit}, _config(exam_id))

    return _to_sheet(exam_id=exam_id, state=state)


def get_exam(graph: CompiledStateGraph, exams: ExamRepository, exam_id: str) -> ExamStatus:
    """현재 상태 조회"""
    state = _load(graph, exams, exam_id)
    phase = state.get('phase', 'generating')

    return ExamStatus(
        exam_id=exam_id,
        phase=phase,
        round=state.get('round', 1),
        notice=state.get('notice', ''),
        questions=_public_question(state),
        result=_to_result(exam_id=exam_id, state=state) if phase == "result" else None,
    )


def submit_answers(graph: CompiledStateGraph, exams: ExamRepository, exam_id: str, answers: list[int | None]) -> ExamResult:
    """답안 제출 -> 채점"""
    state = _load(graph, exams, exam_id)
    if state.get("phase") != "answer":
        raise ConflictError("답안을 제출할 수 있는 상태가 아닙니다.")
    if len(answers) != len(state.get("questions")):
        raise InvalidRequestError(f"답안 수 ({len(answers)})가 문제 수({len(state.get("questions"))}와 다릅니다.") 

    state = graph.invoke({"answers": answers}, _config(exam_id), state["result"])
    # 학습기록 db 저장
    exams.save_round(exam_id, state.get("round", 1))
    return _to_result(exam_id, state)


def retry_exam(graph: CompiledStateGraph, exams: ExamRepository, exam_id: str) -> ExamSheet:
    """틀린 개념으로 다음 회차 생성"""
    state = _load(graph, exams, exam_id)
    if state.get("phase") != "result":
        raise ConflictError("채점이 끝난 뒤에만 다시 풀 수 있습니다.")
    if not state.get("result").get("wrong_concepts"):
        raise ConflictError("틀린 문제가 없습니다.")
    if state.get("round", 1) >= MAX_ROUND:
        raise ConflictError(f"다시 풀기는 {MAX_ROUND - 1} 번까지 할 수 있습니다.")

    state = graph.invoke({'retry': True}, _config(exam_id))
    # 문제 출제
    return _to_sheet(exam_id, state)


def stream_start(graph: CompiledStateGraph, exams: ExamRepository, document_id: int, topic: str, limit: int):
    exam_id = str(uuid4())
    exams.create(exam_id, document_id, topic, limit)
    return _stream(graph, exam_id, {"document_id": document_id, "topic": topic, "limit": limit})


def stream_retry(graph: CompiledStateGraph, exam_id: str):
    _check_retry(_load(graph, exam_id))
    return _stream(graph, exam_id, {"retry": True})
