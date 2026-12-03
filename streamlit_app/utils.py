import os
import requests
from typing import Dict, Any, Optional

API_URL = os.getenv("WAYFINDER_API_URL", "http://127.0.0.1:8000/api/v1")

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