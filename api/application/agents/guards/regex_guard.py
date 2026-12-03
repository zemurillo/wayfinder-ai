"""Detecção local de linguagem ofensiva, sem chamadas a modelos."""

import re

PATROES_OFENSIVOS = [
    r"\b(?:arrombado|babaca|besta|bosta|burro|cabr[aã]o|cacete|caralho|corno)\b",
    r"\b(?:desgra[cç]ado|escroto|est[uú]pido|idiota|imbecil|ot[aá]rio|palha[cç]o)\b",
    r"\b(?:merda|porra|puta|puto|vagabundo|fdp)\b",
    r"\b(?:foda-se|fodido|foder|fodeu)\b",
    r"\b(?:filho|filha) da puta\b",
    r"\bvai tomar no cu\b",
    r"\bvai se foder\b",
    r"\bvai [àa] merda\b",
    r"\bputa que pariu\b",
]


def validar_regex_entrada(texto: str) -> tuple[bool, str]:
    """Valida linguagem inadequada usando regras locais de Regex."""
    for padrao in PATROES_OFENSIVOS:
        if re.search(padrao, texto, flags=re.IGNORECASE):
            return False, "Sua mensagem contém linguagem inadequada. Por favor, reformule sua pergunta de forma respeitosa."
    return True, ""


def contains_offensive_language(text: str) -> bool:
    """Compatibilidade com a interface usada pelas rotas HTTP."""
    valido, _ = validar_regex_entrada(text)
    return not valido