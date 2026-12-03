"""Rotas HTTP integradas com validações determinísticas eficientes."""

import logging
import os
from fastapi import APIRouter, HTTPException, BackgroundTasks
from langchain_core.messages import HumanMessage, AIMessage

from api.adapters.http.schemas import ChatRequest, ChatResponse, HealthCheckResponse
from api.adapters.supabase_repo import SupabaseHistoricoRepository

# Alternância dinâmica entre MCP e Sem MCP
USE_MCP = os.getenv("USE_MCP", "false").lower() == "true"

if USE_MCP:
    from api.application.agents.graph_mcp import app_graph
else:
    from api.application.agents.graph import app_graph

router = APIRouter()
repo = SupabaseHistoricoRepository()
logger = logging.getLogger(__name__)

@router.get("/health", response_model=HealthCheckResponse, tags=["Infraestrutura"])
def health_check():
    return HealthCheckResponse(status="online", version="1.0.0")

@router.post("/chat", response_model=ChatResponse, tags=["Agente Wayfinder"])
async def processar_chat(payload: ChatRequest, background_tasks: BackgroundTasks):
    try:
        # O grafo agora executa: Input Guard (Regex+LLM) -> Orchestrator -> Tools/Response
        config = {"configurable": {"thread_id": payload.session_id}}
        resultado = await app_graph.ainvoke(
            {"messages": [HumanMessage(content=payload.message)]},
            config=config,
        )

        messages = resultado.get("messages", [])
        resposta_final = messages[-1].content if messages else "Sem resposta."

        tools_executadas = [
            call["name"]
            for msg in messages if isinstance(msg, AIMessage) and msg.tool_calls
            for call in msg.tool_calls
        ]

        ultima_mensagem_usuario = next(
            (
                index
                for index in range(len(messages) - 1, -1, -1)
                if isinstance(messages[index], HumanMessage)
            ),
            -1,
        )
        modelos_usados = []
        for msg in messages[ultima_mensagem_usuario + 1 :]:
            if isinstance(msg, AIMessage):
                model_name = (
                    msg.response_metadata.get("model_name")
                    or msg.response_metadata.get("model")
                )
                if model_name and model_name not in modelos_usados:
                    modelos_usados.append(str(model_name))

        # Salva histórico no Supabase
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "user", payload.message)
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "assistant", resposta_final)

        return ChatResponse(
            session_id=payload.session_id,
            response=resposta_final,
            tool_calls_executed=tools_executadas,
            models_used=modelos_usados,
        )

    except Exception as e:
        logger.exception("Erro ao executar o fluxo do agente.")
        raise HTTPException(status_code=500, detail=f"Erro no fluxo do agente: {str(e)}")