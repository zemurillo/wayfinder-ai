"""Rotas HTTP integradas com validações determinísticas eficientes."""

import logging
import os
import re

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from api.adapters.http.schemas import ChatRequest, ChatResponse, HealthCheckResponse
from api.adapters.supabase_repo import SupabaseHistoricoRepository
from api.application.agents.pdf_generator import PDF_OUTPUT_DIRECTORY

# Alternância dinâmica entre MCP e Sem MCP
USE_MCP = os.getenv("USE_MCP", "false").lower() == "true"

if USE_MCP:
    from api.application.agents.graph_mcp import app_graph
else:
    from api.application.agents.graph import app_graph

router = APIRouter()
repo = SupabaseHistoricoRepository()
logger = logging.getLogger(__name__)
_PDF_FILENAME_PATTERN = re.compile(
    r"^roteiro-[a-z0-9-]+-\d+-dias-[0-9a-f]{12}\.pdf$"
)
_PDF_MARKER_PATTERN = re.compile(
    r"PDF_ROTEIRO_GERADO:\s*(roteiro-[a-z0-9-]+-\d+-dias-[0-9a-f]{12}\.pdf)"
)
_PDF_SANDBOX_LINK_PATTERN = re.compile(
    r"sandbox:/((?:[a-z0-9-]+/)*roteiro-[a-z0-9-]+-\d+-dias-[0-9a-f]{12}\.pdf)",
    re.IGNORECASE,
)


def _message_content_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            _message_content_text(block)
            for block in content
            if isinstance(block, (str, list, dict))
        )
    if isinstance(content, dict):
        text = content.get("text")
        return text if isinstance(text, str) else ""
    return ""

@router.get("/health", response_model=HealthCheckResponse, tags=["Infraestrutura"])
def health_check():
    return HealthCheckResponse(status="online", version="1.0.0")


@router.get("/files/pdfs/{filename}", tags=["Arquivos"])
def baixar_pdf_roteiro(filename: str):
    if not _PDF_FILENAME_PATTERN.fullmatch(filename):
        raise HTTPException(status_code=404, detail="Arquivo PDF não encontrado.")

    filepath = (PDF_OUTPUT_DIRECTORY / filename).resolve()
    if filepath.parent != PDF_OUTPUT_DIRECTORY.resolve() or not filepath.is_file():
        raise HTTPException(status_code=404, detail="Arquivo PDF não encontrado.")

    return FileResponse(
        path=filepath,
        media_type="application/pdf",
        filename=filename,
    )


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
        pdf_filename = None
        for msg in messages[ultima_mensagem_usuario + 1 :]:
            if isinstance(msg, AIMessage):
                model_name = (
                    msg.response_metadata.get("model_name")
                    or msg.response_metadata.get("model")
                )
                if model_name and model_name not in modelos_usados:
                    modelos_usados.append(str(model_name))
            if isinstance(msg, (AIMessage, ToolMessage)):
                message_text = _message_content_text(msg.content)
                pdf_match = _PDF_MARKER_PATTERN.search(message_text)
                if pdf_match:
                    pdf_filename = pdf_match.group(1)
                else:
                    sandbox_match = _PDF_SANDBOX_LINK_PATTERN.search(message_text)
                    if sandbox_match:
                        candidate = sandbox_match.group(1).rsplit("/", 1)[-1]
                        if _PDF_FILENAME_PATTERN.fullmatch(candidate):
                            pdf_filename = candidate

        resposta_final = _PDF_MARKER_PATTERN.sub(
            "o arquivo está disponível no botão de download abaixo",
            resposta_final,
        )
        resposta_final = _PDF_SANDBOX_LINK_PATTERN.sub(
            "o arquivo está disponível no botão de download abaixo",
            resposta_final,
        )

        if pdf_filename:
            pdf_path = (PDF_OUTPUT_DIRECTORY / pdf_filename).resolve()
            if (
                not _PDF_FILENAME_PATTERN.fullmatch(pdf_filename)
                or pdf_path.parent != PDF_OUTPUT_DIRECTORY.resolve()
                or not pdf_path.is_file()
            ):
                logger.warning(
                    "O agente informou PDF %s, mas o arquivo não existe na pasta de saída.",
                    pdf_filename,
                )
                pdf_filename = None

        # Salva histórico no Supabase
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "user", payload.message)
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "assistant", resposta_final)

        return ChatResponse(
            session_id=payload.session_id,
            response=resposta_final,
            tool_calls_executed=tools_executadas,
            models_used=modelos_usados,
            pdf_filename=pdf_filename,
        )

    except Exception as e:
        logger.exception("Erro ao executar o fluxo do agente.")
        raise HTTPException(status_code=500, detail=f"Erro no fluxo do agente: {str(e)}")