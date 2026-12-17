"""Validação local de linguagem inadequada."""

from api.application.agents.guards.regex_guard import validar_regex_entrada


def executar_input_guard(texto: str) -> tuple[bool, str]:
    """Rejeita apenas mensagens que contenham linguagem inadequada."""
    return validar_regex_entrada(texto)