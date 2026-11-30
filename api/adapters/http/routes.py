"""Rotas da interface HTTP que expõem o agente para clientes web."""

# APIRouter agrupa os endpoints da API e permite registrá-los na aplicação principal.
from fastapi import APIRouter, HTTPException, BackgroundTasks

# HumanMessage representa a mensagem enviada pelo usuário ao LangGraph.
# AIMessage representa respostas do agente e permite identificar chamadas de ferramentas.
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

# Importa os modelos Pydantic usados para validar e formatar as requisições e respostas.
from api.adapters.http.schemas import ChatRequest, ChatResponse, HealthCheckResponse

# Importa o adaptador responsável por persistir o histórico no Supabase.
from api.adapters.supabase_repo import SupabaseHistoricoRepository

# Importa o grafo LangGraph que executa o agente Wayfinder.
from api.application.agents.graph import app_graph

# Cria o objeto que registra as rotas HTTP deste módulo.
router = APIRouter()

# Cria uma instância do repositório usada para salvar mensagens no histórico.
repo = SupabaseHistoricoRepository()


# Define o endpoint GET /health para informar se a API está disponível.
@router.get("/health", response_model=HealthCheckResponse, tags=["Infraestrutura"])
def health_check():
    # Retorna o estado da aplicação e a versão atual no formato definido pelo schema.
    return HealthCheckResponse(status="online", version="1.0.0")


# Define o endpoint POST /chat para enviar mensagens ao agente Wayfinder.
@router.post("/chat", response_model=ChatResponse, tags=["Agente Wayfinder"])
def processar_chat(payload: ChatRequest, background_tasks: BackgroundTasks):
    try:
        # Executa a inferência no LangGraph com a mensagem do usuário.
        resultado = app_graph.invoke({
            # Converte o texto enviado pelo cliente em uma mensagem humana reconhecida pelo LangChain.
            "messages": [HumanMessage(content=payload.message)]
        })

        # Recupera a lista de mensagens produzidas durante a execução.
        messages = resultado.get("messages", [])

        # Usa a última mensagem como resposta final, ou uma mensagem padrão caso não haja mensagens.
        resposta_final = messages[-1].content if messages else "Sem resposta."

        # Cria uma lista vazia para armazenar os nomes das ferramentas executadas pelo agente.
        tools_executadas = []

        # Percorre todas as mensagens geradas pelo agente.
        for msg in messages:
            # Verifica se a mensagem é uma resposta da IA que solicitou ferramentas.
            if isinstance(msg, AIMessage) and msg.tool_calls:
                # Percorre cada chamada de ferramenta contida nessa mensagem.
                for call in msg.tool_calls:
                    # Adiciona o nome da ferramenta à lista de ferramentas executadas.
                    tools_executadas.append(call["name"])

        # Agenda a persistência da mensagem do usuário em segundo plano no Supabase.
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "user", payload.message)

        # Agenda a persistência da resposta do agente em segundo plano no Supabase.
        background_tasks.add_task(repo.salvar_mensagem, payload.session_id, "assistant", resposta_final)

        # Monta a resposta HTTP usando o session_id recebido e os dados produzidos pelo agente.
        return ChatResponse(
            session_id=payload.session_id,
            response=resposta_final,
            tool_calls_executed=tools_executadas
        )

    except Exception as e:
        # Converte qualquer erro interno em uma resposta HTTP com status 500.
        raise HTTPException(status_code=500, detail=f"Erro ao processar agente: {str(e)}")