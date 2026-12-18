from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnablePassthrough
from langchain_core.vectorstores import VectorStore
from langchain_core.output_parsers import StrOutputParser

from .outputs import Quiz
from .prompts import QUIZ_PROMPT, REWRITE_PROMPT
from .state import ExamState

from dataclasses import dataclass
import random 
from typing import Protocol

MIN_SCORE = 0.45
MIN_RELEVANCE = 0.9

class ChunkSource(Protocol):
    """
    ... : 선언이고, 실제 구현은 다른 곳에 해놨어
    """

    def chunks(self, document_id: int) -> list[Document]: ...
    def get(self, chunk_id: int, document_id: int) -> Document | None: ...
    def search(self, document_id: int, query: str, k: int) -> list[tuple[Document, float]]: ...


@dataclass
class Deps:
    llm: BaseChatModel
    source: ChunkSource


def to_context(doc) -> dict:
    return {
        'chunk_id': doc.metadata['chunk_id'],
        'section': doc.metadata['section'],
        'pages': doc.metadata['pages'],
        'text': doc.page_content
    }


def make_nodes(deps: Deps) -> dict:

    quiz_chain = QUIZ_PROMPT | deps.llm.with_structured_output(Quiz)
    rewrite_chain = (
        {
            'query': RunnablePassthrough(),
        }
        | REWRITE_PROMPT
        | deps.llm
        | StrOutputParser()
    )
    source = deps.source

    def grade(state: ExamState) -> dict:
        # 문제 가져오기
        questions = state['questions']

        # 답변 가져오기
        answers = state.get("answers") or []

        items = []
        for i, q in enumerate(questions):
            selected = answers[i] if i < len(answers) else None
            if selected is not None and selected not in range(4):
                raise ValueError(f"{q['no']}번 문제의 보기 번호가 올바르지 않습니다.")
            items.append(
                {
                    "no": q['no'],
                    "question": q['question'],
                    "correct": selected == q['answer_index'],
                    "your_answer": q['options'][selected] if selected is not None else None,
                    "correct_answer": q['options'][q['answer_index']],
                    "explanation": q['explanation'],
                    "concept": q['concept'],
                    "section": q['section'],
                    "pages": q['pages'],
                    "chunk_id": q['chunk_id'] # 다시 풀기를 위해
                }
            )

        # 틀린문제 수집
        wrong = [item for item in items if not item["correct"]]
        return {
            "phase": "result",
            "result": {
                "total": len(items),
                "correct": len(items) - len(wrong),
                "items": items,
                "wrong_concepts": list(
                    dict.fromkeys(item["concept"] for item in wrong)
                ),
            },
        }

    def prepare(state: ExamState) -> dict:
        """문제 수 만큼 자료 추출(조각 하나가 문제 하나)"""
        topic = state.get('topic', '').strip()
        documents = source.chunks(state["document_id"])
        n = len(documents)

        # 사용자가 요청한 문제 수(없으면 5) => min( , n) => n 보다 많이 낼수 없게 => 최소 1문제
        requested = state.get('limit', 5)
        limit = max(1, min(requested, n))

        reset = {
            'requested': requested,
            'phase': 'generating',
            'round': 1, 
            'retry': False,
            'questions': [],
            'answers': [],
            'result': {},
        }

        if topic:
            scored = source.search(state["document_id"], rewrite_chain.invoke(topic), k=n)
            top = scored[0][1]
            if top < MIN_SCORE:
                return {**reset, 'limit': 0, 'contexts': [], 'notice': f"자료에서 {topic}와 관련된 내용을 찾지 못했습니다."}

            key = topic.replace(' ', '')
            docs = [d for d, score in scored if score >= top * MIN_RELEVANCE
                    or key in d.metadata['section'].replace(' ', '')][:limit]
        else:
            docs = [documents[random.randrange(i * n // limit, (i + 1) * n // limit)] for i in range(limit)]

        notice = ''
        if len(docs) < requested:
            notice = f"요청한 {requested} 문제 중 {len(docs)} 문제만 출제"
        return {**reset, 'limit': len(docs), 'contexts': [to_context(d) for d in docs], 'notice': notice}

    # 다시풀기 노드
    def prepare_retry(state: ExamState) -> dict:
        # 틀린문제의 자료로 다음회차의 시험문제 목록 생성
        wrong = [it for it in state['result']['items'] if not it['correct']]

        contexts = []
        for it in wrong:
            doc = source.get(state["chunk_id"], it["document_id"])
            if doc is None:
                continue
            ctx = to_context(doc)
            ctx['prev_question'] = it['question']
            ctx['concept'] = it['concept']
            contexts.append(ctx)
        return {
            'limit': len(contexts),
            'contexts': contexts,
            'questions': [],
            'notice': '' if contexts else '틀린 문제가 없습니다.',
            'answer': [],
            'result': {},
            'phase': 'generating',
            'round': state.get('round') + 1,
            'retry': False,
        }


    def generate_question(state: ExamState) -> dict:
        topic = state.get('topic', '').strip()

        done = state['questions']
        ctx = state['contexts'][len(done)]

        scope = f'<주제>{topic}</주제>' if topic else '주제 지정 없음'

        # 다시 출제할 때 직전 문제 알려주기
        if ctx.get('prev_question'):
            scope = f"""개념 : {ctx['concept']}
            직전에 틀린 문제 : {ctx['prev_question']}
            같은 개념을 다른 각도에서 묻는 새 문제를 만드세요. 직전 문제와 같은 질문은 안됩니다.
    """

        if done:
            scope += '\n이미 낸 문제(같은 내용을 다시 묻지 마세요.):\n' + '\n'.join(f"- {q['question']}" for q in done)

        quiz = quiz_chain.invoke({'context': ctx['text'], 'scope': scope})
        options = [quiz.answer] + quiz.distractors
        random.shuffle(options)
        questions = {
            "no": len(done) + 1,
            "question": quiz.question,
            "options": options,
            "answer_index": options.index(quiz.answer),
            "explanation": quiz.explanation,
            "concept": quiz.concept,
            "section": ctx['section'],
            "pages": ctx['pages'],
            "chunk_id": ctx['chunk_id']
        }

        is_last = len(done) + 1 == len(state['contexts'])

        return {"questions": done+[questions], 'phase': 'answer' if is_last else 'generating'}

    return {
        "prepare": prepare,
        "prepare_retry": prepare_retry,
        "generate_question": generate_question,
        "grade": grade,
    }


# 분기함수
def route_start(state: ExamState) -> str:
    if state.get('phase') == 'answer':
        return "grade"
    if state.get('phase') == 'result' and state.get('phase') == 'retry':
        return "retry"
    return 'prepare'

def route_after_prepare(state:ExamState) -> str:
    return 'generate' if state['contexts'] else 'empty'

def route_more(state:ExamState) -> str:
    return 'more' if len(state['questions']) < len(state['contexts']) else 'done'