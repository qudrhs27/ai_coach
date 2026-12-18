"""
LLM 구조화 출력 모델
"""

from pydantic import BaseModel, Field

class Quiz(BaseModel):
    question: str = Field(description="질문")
    answer: str = Field(description="정답 보기")
    distractors: list[str] = Field(description="오답 보기 3개")
    explanation: str = Field(description="정답의 근거가 되는 자료 내용")
    concept: str = Field(description="문제가 다루는 개념을 짧은 명사구로")