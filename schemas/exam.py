from pydantic import BaseModel, Field
from typing import Annotated, Literal

OptionIndex = Annotated[int, Field(ge=0, le=3)]
Phase = Literal['generating', 'answer', 'result']

# 요청
class ExamStartRequest(BaseModel):
    document_id: int = Field(description="출제할 자료 ID")
    topic: str = Field(default="", description="비우면 AI 직접 출제")
    limit: int = Field(default=5, description="문제 수(1~30)", ge=1, le=30)

# 답변 전송
class AnswerSubmitRequest(BaseModel):
    answers: list[OptionIndex | None] = Field(description="문제 순서대로 고른 보기번호(0~3). 답하지 않은 문제는 null",
                                              examples=[[1,0,3,2,None]]
                                            )

# 응답
# 문제 1개 구조
class QuestionPublic(BaseModel):
    no: int
    question: str
    options: list[str]


# 시험지 구조
class ExamSheet(BaseModel):
    exam_id: str
    round: int
    notice: str
    questions: list[QuestionPublic]


# 채점결과
class ResultItem(BaseModel):
    no: int
    question: str
    correct: bool
    your_answer: str | None
    correct_answer: str
    explanation: str
    concept: str
    section: str | None
    pages: str


class ExamResult(BaseModel):
    exam_id: str
    round: int
    total: int
    correct: int
    items: list[ResultItem]
    wrong_concepts: list[str]
    can_retry: bool


class ExamStatus(BaseModel):
    """새로고침 시"""
    
    exam_id: str
    phase: Phase
    round: int
    notice: str
    questions: list[QuestionPublic]
    result: ExamResult | None = None