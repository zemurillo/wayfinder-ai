from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, SystemMessage, AIMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from api.application.agents.tools import (
    pesquisar_passagens_web,
    calcular_viabilidade_milhas,
    gerar_pdf_roteiro
)
from api.application.agents.prompt_templates import SYSTEM_PROMPT
from api.application.agents.guards.input_validator import executar_input_guard

# 1. Estado do Grafo
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    is_valid: bool

# 2. Ferramentas e LLM
todas_tools = [pesquisar_passagens_web, calcular_viabilidade_milhas, gerar_pdf_roteiro]
llm = ChatGroq(model="openai/gpt-oss-120b")
llm_with_tools = llm.bind_tools(todas_tools)


# --- NÓ 1: VALIDADOR DE ENTRADA (REGEX + LLM) ---
def input_guard_node(state: AgentState):
    messages = state["messages"]
    
    # Pega a última mensagem enviada pelo usuário
    ultima_mensagem_user = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage) or (isinstance(msg, tuple) and msg[0] == "user"):
            ultima_mensagem_user = msg.content if isinstance(msg, HumanMessage) else msg[1]
            break
            
    is_approved, mensagem_erro = executar_input_guard(ultima_mensagem_user)
    
    if not is_approved:
        # Se for reprovado, grava a mensagem de recusa e marca a flag is_valid como False
        return {
            "messages": [AIMessage(content=mensagem_erro)],
            "is_valid": False
        }
        
    return {"is_valid": True}


# --- NÓ 2: AGENTE ORQUESTRADOR ---
def orchestrator_node(state: AgentState):
    messages = list(state["messages"])
    
    # Injeta o System Prompt se ainda não existir
    if not any(isinstance(m, SystemMessage) or (isinstance(m, tuple) and m[0] == "system") for m in messages):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))
        
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


# --- FUNÇÃO DE ROTEAMENTO CONDICIONAL ---
def decidir_proximo_passo(state: AgentState):
    # Se o Input Guard reprovou, encerra o fluxo imediatamente
    if not state.get("is_valid", True):
        return END
    return "orchestrator"


# --- MONTAGEM DO GRAFO ---
workflow = StateGraph(AgentState)

# Nós
workflow.add_node("input_guard", input_guard_node)
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("tools", ToolNode(todas_tools))

# Arestas e Roteamento
workflow.add_edge(START, "input_guard")

# Decisão após Input Guard: se aprovado vai pro Orchestrator, se reprovado vai pro END
workflow.add_conditional_edges(
    "input_guard",
    decidir_proximo_passo,
    {
        "orchestrator": "orchestrator",
        END: END
    }
)

# Decisão no Orchestrator: se pediu Tool vai pra 'tools', senão encerra
workflow.add_conditional_edges(
    "orchestrator",
    tools_condition,
    {
        "tools": "tools",
        END: END
    }
)

workflow.add_edge("tools", "orchestrator")

# O MemorySaver guarda checkpoints do estado do grafo apenas na memória deste processo.
# Cada thread_id identifica uma conversa; use o mesmo nas invocações seguintes para
# restaurar o histórico. Os dados são perdidos quando o processo reinicia.
checkpointer = MemorySaver()
# O checkpointer permite ao LangGraph salvar e recuperar o estado entre invocações.
app_graph = workflow.compile(checkpointer=checkpointer)