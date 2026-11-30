"""Rotas da interface HTTP que expõem o agente para clientes web."""

import os
from fastapi import APIRouter, HTTPException, BackgroundTasks
from langchain_core.messages import HumanMessage, AIMessage

# Importa os modelos Pydantic usados para validar e formatar as requisições e respostas.
from api.adapters.http.schemas import ChatRequest, ChatResponse, HealthCheckResponse

# Importa o adaptador responsável por persistir o histórico no Supabase.
from api.adapters.supabase_repo import SupabaseHistoricoRepository

# --- Alternância dinâmica entre MCP e Sem MCP via .env ---
USE_MCP = os.getenv("USE_MCP", "false").lower() == "true"

if USE_MCP:
    from api.application.agents.graph_mcp import app_graph
else:
    from api.application.agents.graph import app_graph
# --------------------------------------------------------

# Cria o objeto que registra as rotas HTTP deste módulo.
router = APIRouter()

# Cria uma instância do repositório usada para salvar mensagens no histórico.
repo = SupabaseHistoricoRepository()


# Define o endpoint GET /health para informar se a API está disponível.
@router.get("/health", response_model=HealthCheckResponse, tags=["Infraestrutura"])
def health_check():
    return HealthCheckResponse(status="online", version="1.0.0")


# Define o endpoint POST /chat para enviar mensagens ao agente Wayfinder.
@router.post("/chat", response_model=ChatResponse, tags=["Agente Wayfinder"])
def processar_chat(payload: ChatRequest, background_tasks: BackgroundTasks):
    try:
        # Executa a inferência no LangGraph com a mensagem do usuário.
        resultado = app_graph.invoke({
            "messages": [HumanMessage(content=payload.message)]
        })

        messages = resultado.get("messages", [])

        # Usa a última mensagem como resposta final, ou uma mensagem padrão caso não haja mensagens.
        resposta_final = messages[-1].content if messages else "Sem resposta."

        tools_executadas = []

        # Percorre as mensagens para registrar quais ferramentas foram acionadas.
        for msg in messages:
            if isinstance(msg, AIMessage) and msg.tool_calls:
                for call in msg.tool_calls:
                    tools_executadas.append(call["name"])

        # Agenda a persistência da mensagem do usuário em segundo plano no Supabase.
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "user", payload.message)

        # Agenda a persistência da resposta do agente em segundo plano no Supabase.
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "assistant", resposta_final)

        return ChatResponse(
            session_id=payload.session_id,
            response=resposta_final,
            tool_calls_executed=tools_executadas
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao processar agente: {str(e)}")