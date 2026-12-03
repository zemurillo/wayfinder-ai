"""Sanitização local de conteúdo gerado pelo agente."""

import os

def validar_resposta_saida(pergunta: str, resposta: str) -> tuple[bool, str]:
    """Valida a integridade da resposta gerada sem realizar chamadas a LLMs."""
    if os.getenv("ENABLE_OUTPUT_VALIDATION", "true").lower() != "true":
        return True, resposta

    if not resposta or len(resposta.strip()) == 0:
        return False, "Não foi possível gerar uma resposta válida. Por favor, tente novamente."
        
    return True, resposta