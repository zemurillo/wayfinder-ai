import asyncio
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, SystemMessage, AIMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from api.application.agents.chat_model import create_chat_model
from api.application.agents.mcp_client import obter_ferramentas_mcp
from api.application.agents.prompt_templates import SYSTEM_PROMPT
from api.application.agents.guards.input_validator import executar_input_guard


# 1. Estado do Grafo (Idêntico ao graph.py)
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    is_valid: bool


# 2. Carregamento Assíncrono Seguro das Ferramentas MCP
def _carregar_tools_mcp():
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(obter_ferramentas_mcp())


mcp_tools = _carregar_tools_mcp()
# 3. LLM com binding das ferramentas vindas do MCP
# 3. LLM com binding das ferramentas vindas do MCP
llm_with_tools = create_chat_model(tools=mcp_tools)


# --- NÓ 1: VALIDADOR DE ENTRADA (REGEX + LLM) ---
def input_guard_node(state: AgentState):
    messages = state["messages"]

    ultima_mensagem_user = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage) or (
            isinstance(msg, tuple) and msg[0] == "user"
        ):
            ultima_mensagem_user = (
                msg.content if isinstance(msg, HumanMessage) else msg[1]
            )
            break

    is_approved, mensagem_erro = executar_input_guard(ultima_mensagem_user)

    if not is_approved:
        return {"messages": [AIMessage(content=mensagem_erro)], "is_valid": False}

    return {"is_valid": True}


# --- NÓ 2: AGENTE ORQUESTRADOR ---
def orchestrator_node(state: AgentState):
    messages = list(state["messages"])

    if not any(
        isinstance(m, SystemMessage)
        or (isinstance(m, tuple) and m[0] == "system")
        for m in messages
    ):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))

    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


# --- FUNÇÃO DE ROTEAMENTO CONDICIONAL ---
def decidir_proximo_passo(state: AgentState):
    if not state.get("is_valid", True):
        return END
    return "orchestrator"


# --- MONTAGEM DO GRAFO ---
workflow = StateGraph(AgentState)

# Nós
workflow.add_node("input_guard", input_guard_node)
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("tools", ToolNode(mcp_tools))

# Arestas e Roteamento
workflow.add_edge(START, "input_guard")

workflow.add_conditional_edges(
    "input_guard", decidir_proximo_passo, {"orchestrator": "orchestrator", END: END}
)

workflow.add_conditional_edges(
    "orchestrator", tools_condition, {"tools": "tools", END: END}
)

workflow.add_edge("tools", "orchestrator")

checkpointer = MemorySaver()
app_graph = workflow.compile(checkpointer=checkpointer)