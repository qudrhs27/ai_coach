from langgraph.graph import StateGraph, START, END

from .nodes import Deps, make_nodes, route_after_prepare, route_more, route_start
from .state import ExamState


def build_graph(deps: Deps, checkpointer):
    graph = StateGraph(ExamState)

    for name, node in make_nodes(deps).items():
        graph.add_node(name, node)

    graph.add_conditional_edges(START, route_start, {"grade": "grade", "prepare": "prepare", "retry": "prepare_retry"})

    for node in ("prepare", "prepare_retry"):
        graph.add_conditional_edges(node, route_after_prepare, {'generate': 'generate_question', 'empty': END})

    graph.add_conditional_edges("generate_question", route_more, {'more': 'generate_question', 'done': END})
    graph.add_edge('grade', END)

    # 문제를 만드는 실행과 채점하는 싫행이 따로 발생하기 때문에 문제와 정답을 기억해 둘곳
    return graph.compile(checkpointer=checkpointer)