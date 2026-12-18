from repository.model.exam import CoachExamRound, CoachExamItem, CoachExam
from sqlalchemy.orm import sessionmaker


class ExamRepository:
    # 생성자
    def __init__(self, session_factory: sessionmaker):
        self._session = session_factory

    def create(self, exam_id: str, document_id: int, topic: str, requested: int) -> None:
        """시험 등록"""
        with self._session() as db:
            db.add(
                CoachExam(id=exam_id, document_id=document_id, topic=topic or None, requested=requested)
            )
            db.commit()


    def save_round(self, exam_id: str, round_no: int, result: dict) -> None:
        """그래프 채점 결과 등록 : state['graph']"""
        with self._session() as db:
            row = CoachExamRound(
                exam_id=exam_id,
                round_no=round_no,
                total=result["total"],
                correct=result["correct"],
            )
            row.items = [
                CoachExamItem(
                    question_no = it["no"],
                    question=it["question"],
                    yout_answer=it["your_answer"],
                    correct_answer=it["correct_answer"],
                    is_correct=it["correct"],
                    concept=it["concept"],
                    section=it["section"],
                    pages=it["pages"] or None,
                    explanation=it["explanation"],
                ) for it in result["items"]
            ]
            db.add(row)
            db.commit()
