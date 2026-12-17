import os
import re
import requests
from typing import Dict, Any, Optional



import os
import streamlit as st

try:
    API_URL = st.secrets["WAYFINDER_API_URL"]
except Exception:
    API_URL = os.getenv("WAYFINDER_API_URL", "http://127.0.0.1:8000/api/v1")

API_URL = API_URL.rstrip("/")




_PDF_FILENAME_PATTERN = re.compile(
    r"roteiro-[a-z0-9-]+-\d+-dias-[0-9a-f]{12}\.pdf",
    re.IGNORECASE,
)


def extrair_nome_pdf(texto: str) -> Optional[str]:
    """Localiza um PDF nas respostas do agente, inclusive links sandbox antigos."""
    match = _PDF_FILENAME_PATTERN.search(texto)
    if not match:
        return None

    filename = match.group(0)
    return filename if _PDF_FILENAME_PATTERN.fullmatch(filename) else None


def limpar_link_pdf(texto: str) -> str:
    """Substitui referências internas ao sandbox por uma instrução para o botão."""
    texto = re.sub(
        r"\[([^\]]+)\]\(sandbox:/[^)\s]+\.pdf\)",
        "o arquivo está disponível no botão de download abaixo",
        texto,
        flags=re.IGNORECASE,
    )
    texto = re.sub(
        r"sandbox:/[^\s)]+\.pdf",
        "o arquivo está disponível no botão de download abaixo",
        texto,
        flags=re.IGNORECASE,
    )
    texto = re.sub(
        r"PDF_ROTEIRO_GERADO:\s*roteiro-[a-z0-9-]+-\d+-dias-[0-9a-f]{12}\.pdf",
        "o arquivo está disponível no botão de download abaixo",
        texto,
        flags=re.IGNORECASE,
    )
    return texto


def baixar_pdf_api(filename: str) -> bytes:
    """Obtém o PDF pela API para que o Streamlit possa oferecê-lo ao navegador."""
    response = requests.get(
        f"{API_URL.rstrip('/')}/files/pdfs/{filename}",
        timeout=60,
    )
    response.raise_for_status()
    return response.content


def enviar_mensagem_api(session_id: str, message: str) -> Optional[Dict[str, Any]]:
    """Envia a pergunta do usuário para o endpoint POST /api/v1/chat da API FastAPI."""
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={"session_id": session_id, "message": message},
            timeout=60
        )
        if response.status_code == 200:
            return response.json()
        return {
            "response": f"Erro na API ({response.status_code}): {response.text}",
            "tool_calls_executed": [],
            "models_used": [],
        }
    except requests.exceptions.ConnectionError:
        return {
            "response": "⚠️ Não foi possível conectar ao servidor backend. Certifique-se de que a API FastAPI está rodando na porta 8000.",
            "tool_calls_executed": [],
            "models_used": [],
        }
    except Exception as e:
        return {
            "response": f"Erro inesperado ao se comunicar com a API: {str(e)}",
            "tool_calls_executed": [],
            "models_used": [],
        }