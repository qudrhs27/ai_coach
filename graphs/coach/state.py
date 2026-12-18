from typing import TypedDict

class ExamState(TypedDict, total=False):
    document_id: int
    topic: str
    limit: int # 입력: 요청한 문제 수 -> prepare 후 실제 문제 수
    requested: int # 사용자가 요청한 문제 수
    contexts: list[dict] # 문제별 자료 수
    questions: list[dict] # 생성된 문제들
    notice: str # 화면에 보여줄 안내(부족하거나 없는 경우 메세지)
    answers: list[int | None]
    phase: str # generating -> answer -> result
    result: dict # 채점 결과
    retry: bool # 입력값 저장 : 다시풀기 선택여부
    round: int # 몇 번째 회차인지