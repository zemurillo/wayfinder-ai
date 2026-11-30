import asyncio
import nest_asyncio
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import ToolNode, tools_condition
# O cliente MCP fornece as ferramentas anunciadas pelo servidor para o agente.
# Os detalhes de conexão com o servidor ficam encapsulados nessa função cliente.
from api.application.agents.mcp_client import obter_ferramentas_mcp

# Permite executar o carregamento assíncrono das ferramentas mesmo quando já existe
# um event loop ativo, como pode ocorrer ao executar a API com Uvicorn.
nest_asyncio.apply()

def _carregar_tools():
    try:
        # Reutiliza o event loop atual quando já existe um.
        loop = asyncio.get_event_loop()
    except RuntimeError:
        # Cria e registra um event loop se ainda não houver um disponível.
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    # Aguarda a resposta do cliente MCP e retorna as ferramentas disponibilizadas.
    return loop.run_until_complete(obter_ferramentas_mcp())

# Busca as ferramentas do servidor MCP durante a inicialização deste módulo.
mcp_tools = _carregar_tools()

# Cria o modelo de linguagem e disponibiliza a ele as ferramentas recebidas do MCP.
llm = ChatGroq(model="llama-3.3-70b-versatile")
llm_with_tools = llm.bind_tools(mcp_tools)

def agent_node(state):
    # Envia o histórico de mensagens ao modelo, que pode responder ou solicitar ferramentas.
    messages = state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

# Monta o fluxo do agente: o modelo pode encaminhar chamadas para o nó de ferramentas.
workflow = StateGraph(dict)

workflow.add_node("agent", agent_node)
# O ToolNode executa as ferramentas MCP solicitadas pelo modelo e adiciona os resultados ao fluxo.
workflow.add_node("tools", ToolNode(mcp_tools))

workflow.add_edge(START, "agent")
# Direciona para as ferramentas quando o modelo as solicita; caso contrário, encerra o fluxo.
workflow.add_conditional_edges("agent", tools_condition)
# Após executar ferramentas, retorna ao agente para que ele avalie os resultados.
workflow.add_edge("tools", "agent")

# Compila o fluxo para que possa ser invocado pela aplicação.
app_graph = workflow.compile()