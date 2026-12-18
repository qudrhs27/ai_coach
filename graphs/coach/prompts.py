from langchain_core.prompts import ChatPromptTemplate


QUIZ_PROMPT = ChatPromptTemplate.from_messages([
    ('system', '당신은 학습 코치입니다. <자료>만 근거로 4지선다 객관식 문제 1개를 생성하세요.\n'
    '- <주제>가 있으면 그 범위의 구체적 내용을, 없으면 자료의 핵심 개념을 물으세요.\n'
    '- 문제는 자료를 보지 않은 사람도 문장만 읽고 이해할 수 있어야 합니다.\n'
    '- 주제나 제목 자체를 묻는 문제는 만들지 마세요.\n'
    '- 정답은 자료에 명확한 근거가 있어야 합니다.\n'
    '- 오답 3개는 정답과 같은 범주의 개념으로 구성하세요.\n'
    '- "자료에서", "자료에 따르면" 같은 표현은 질문에 쓰지 마세요.\n'
    '- 보기들의 길이와 표현 형식을 비슷하게 맞추세요.\n'),
    ('human', '<자료>\n{context}\n</자료>\n\n{scope}')
])

REWRITE_PROMPT = ChatPromptTemplate.from_messages([
    ('system', '사용자가 입력한 학습 주제를 문서 검색용 검색어로 바꾸세요.\n'
    '- 한글 용어에는 영문 표기를 함께 적습니다.\n'
    '- 관련 키워드(명령어, 동의어)를 3~5개 덧붙입니다.\n'
    '- 설명 없이 검색어 한 줄만 출력합니다.'),
    ('human', '{query}')
])