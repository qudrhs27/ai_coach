from typing import Annotated
from fastapi import Depends, Request
from langgraph.graph.state import CompiledStateGraph
from repository.chunk_repository import ChunkRepository
from repository.document_repository import DocumentRepository
from repository.exam_repository import ExamRepository

def get_study_graph(request: Request) -> CompiledStateGraph:
    """lifespan에서 만들어 둔 학습코치 그래프 yield 시킨 거"""
    return request.state.study_graph


def get_document_repo(request: Request) -> DocumentRepository:
    return request.state.document_repo


def get_chunk_repo(request: Request) -> ChunkRepository:
    return request.state.chunk_repo


def get_exam_repo(request: Request) -> ExamRepository:
    return request.state.exam_repo


StudyGraph = Annotated[CompiledStateGraph, Depends(get_study_graph)]
DocumentRepo = Annotated[DocumentRepository, Depends(get_document_repo)]
ChunkRepo = Annotated[ChunkRepository, Depends(get_chunk_repo)]
ExamRepo = Annotated[ExamRepository, Depends(get_exam_repo)]