import os
from typing import Any, Sequence

from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI


OPENAI_MODEL = "gpt-4o-mini"
GROQ_MODEL = "openai/gpt-oss-120b"


def create_chat_model(
    *,
    tools: Sequence[BaseTool] | None = None,
    temperature: float | None = None,
) -> Runnable:
    """Cria um modelo OpenAI com fallback para Groq quando as chaves estão disponíveis."""
    model_options: dict[str, Any] = {}
    if temperature is not None:
        model_options["temperature"] = temperature

    models: list[Runnable] = []
    if os.getenv("OPENAI_API_KEY"):
        models.append(ChatOpenAI(model=OPENAI_MODEL, **model_options))
    if os.getenv("GROQ_API_KEY"):
        models.append(ChatGroq(model=GROQ_MODEL, **model_options))

    if not models:
        raise RuntimeError(
            "Configure OPENAI_API_KEY ou GROQ_API_KEY para habilitar o modelo de chat."
        )

    if tools is not None:
        models = [model.bind_tools(list(tools)) for model in models]

    if len(models) == 1:
        return models[0]
    return models[0].with_fallbacks(models[1:])
