from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import ToolNode, tools_condition
from api.application.agents.tools import gerar_pdf_roteiro

tools_roteiro = [gerar_pdf_roteiro]

llm = ChatGroq(model="llama-3.3-70b-versatile")

model_name="openai/gpt-oss-120b",
llm_with_tools = llm.bind_tools(tools_roteiro)

SYSTEM_PROMPT = (
    "Você é o Wayfinder Roteiros, um especialista em planejamento detalhado de viagens. "
    "Ao receber um destino, número de dias e estilo do viajante, monte um itinerário dia a dia completo "
    "com horários, sugestões de passeios e restaurantes. "
    "Sempre que o usuário solicitar a versão em PDF ou quando terminar de montar o roteiro, invoque a ferramenta "
    "'gerar_pdf_roteiro' para entregar o arquivo pronto para download."
)

def agent_node(state):
    messages = state["messages"]
    
    # Adiciona prompt de sistema se for a primeira mensagem
    if len(messages) == 1:
        messages = [("system", SYSTEM_PROMPT)] + messages
        
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

workflow = StateGraph(dict)

workflow.add_node("agent", agent_node)
workflow.add_node("tools", ToolNode(tools_roteiro))

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", tools_condition)
workflow.add_edge("tools", "agent")

itinerary_graph = workflow.compile()