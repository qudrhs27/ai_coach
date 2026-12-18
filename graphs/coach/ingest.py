# ingest.py
"""
ingest : 외부 데이터를 시스템이나 저장소로 수집하는 과정
"""
import re
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

PAGE_NO = re.compile(r'^\s*\d+\s*/\s*\d+\s*$')    # "13/23"
TITLE = re.compile(r'^\s*\d+_(.+)$')              # "03_블록 맵핑" → "블록 맵핑"
MIN_TEXT = 40 # 그림만 있는 장, 표지 제외 
TARGET = 400  # 한 조각 단위
MAX_PIECE = 800
SLIDE_RATIO = 0.3 # 제목 형식인 쪽이 이 비율 이상이면 슬라이드형


_splitter = RecursiveCharacterTextSplitter(chunk_size=MAX_PIECE, chunk_overlap=0)

def parse_slide(raw: str) -> tuple[str | None, str]:
    """슬라이드 텍스트를 (제목, 본문)으로 나눈다. 쪽 번호 줄은 버린다."""
    lines = [l for l in raw.splitlines() if l.strip() and not PAGE_NO.match(l)]
    title = None
    if lines and TITLE.match(lines[0]):
        title = TITLE.match(lines[0]).group(1).strip()
        lines = lines[1:]
    return title, '\n'.join(lines).strip()


def build_chunks(pages: list[Document]) -> list[Document]:
    # 일반 pdf or 슬라이드 ppt
    parsed = [
        (parse_slide(p.page_content), p.metadata.get("page_label", "")) for p in pages
        ]
    parsed = [
        (title, text, label) for (title, text), label in parsed if len(text) >= MIN_TEXT
    ]

    if not parsed:
        return []
    is_slide = sum(1 for title, _, _ in parsed if title) / len(parsed) >= SLIDE_RATIO

    documents, texts, labels, section_now = [], [], [], None

    def flush():
        if texts:
            uniq = list(dict.fromkeys(l for l in labels if l))
            pages_label = "" if not uniq else uniq[0] if len(labels) == 1 else f'{uniq[0]}~{uniq[-1]}'
            body = '\n\n'.join(texts)
            documents.append(Document(
                page_content=f'[{section_now}]\n{body}' if section_now else body,
                metadata={'chunk_id': len(documents), 'pages': pages_label, 'section': section_now},
            ))
            texts.clear()
            labels.clear()

    for title, text, label in parsed:
        if is_slide:
            section = title or section_now
            if section != section_now:
                flush()
                section_now = section
        pieces = _splitter.split_text(text) if len(text) > MAX_PIECE else [text]

        for piece in pieces:
            texts.append(piece)
            labels.append(label)
            if sum(map(len, texts)) >= TARGET:
                flush()

    flush()

    if is_slide:
        documents = [d for d in documents if d.metadata['section']]

    return documents