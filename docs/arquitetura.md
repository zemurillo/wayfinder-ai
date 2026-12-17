# Arquitetura

> 🇬🇧 *An English version of this document is available [below](#architecture-en).*

## Visão geral

O sistema separa explicitamente o **frontend Streamlit**, o **backend FastAPI**,
o **agente LangGraph** e o **banco de dados Supabase**. O Streamlit chama a API
por HTTP; a API orquestra o agente e, quando configurado, persiste o histórico
de conversas no Supabase. A API seleciona o grafo local ou o grafo que carrega
ferramentas via MCP, conforme `USE_MCP`. A aplicação Streamlit e a API estão
implantadas em produção.

```mermaid
flowchart TD
    U([Usuário]) -->|Chat| UI[Streamlit]
    UI -->|POST /api/v1/chat| API[FastAPI]
    API -->|USE_MCP=false| LOCAL[LangGraph local]
    API -->|USE_MCP=true| GRAPH_MCP[LangGraph MCP]

    LOCAL --> GUARD[Input guard - Regex]
    GRAPH_MCP --> GUARD
    GUARD -->|Palavrão detectado| REFUSAL[Recusa]
    GUARD -->|Aprovada| ORCH[Orquestrador]
    REFUSAL --> API

    ORCH --> MODEL[OpenAI gpt-4o-mini]
    MODEL --> ORCH
    MODEL -->|Fallback| GROQ[Groq openai/gpt-oss-120b]
    GROQ --> ORCH

    ORCH -->|Ferramentas locais| LOCAL_TOOLS[ToolNode local]
    ORCH -->|Ferramentas MCP| MCP_CLIENT[Cliente MCP]
    MCP_CLIENT <-->|STDIO| MCP_SERVER[FastMCP local]
    LOCAL_TOOLS -->|Pesquisa de voos| FLIGHTS[SerpAPI / Google Flights]
    MCP_SERVER -->|Pesquisa de voos| FLIGHTS
    LOCAL_TOOLS -->|Calcula CPM| CPM[Cálculo de milhas]
    MCP_SERVER -->|Calcula CPM| CPM
    LOCAL_TOOLS -->|Gera PDF| PDF_DIR[(PDFs no disco da API)]
    MCP_SERVER -->|Gera PDF| PDF_DIR
    LOCAL_TOOLS --> ORCH
    MCP_CLIENT --> ORCH

    ORCH -->|Resposta final| API
    API -.->|Gravação opcional em segundo plano| DB[(Supabase / PostgreSQL)]
    UI -->|"GET /api/v1/files/pdfs/{filename}"| API
    API -->|Lê PDF| PDF_DIR
    API -->|Resposta e download| UI
```

## Grafo do agente

O grafo principal (`graph.py`) e a variante MCP (`graph_mcp.py`) compartilham
o padrão de validação, orquestração e uso de ferramentas:

```mermaid
flowchart TD
    START([START]) --> MODE{USE_MCP?}
    MODE -->|Não| LOCAL_GRAPH[LangGraph local]
    MODE -->|Sim| MCP_GRAPH[LangGraph MCP]
    LOCAL_GRAPH --> GUARD
    MCP_GRAPH --> GUARD
    GUARD{Palavrão detectado?}
    GUARD -->|Sim| REFUSAL[Recusa por linguagem inadequada]
    REFUSAL --> END([END])
    GUARD -->|Não| ORCH[Orquestrador]
    ORCH -->|Resposta final| END
    ORCH -->|Chamada de ferramenta local| LOCAL_TOOLS[ToolNode - ferramentas locais]
    LOCAL_TOOLS --> ORCH
    ORCH -->|Chamada de ferramenta MCP| MCP_TOOLS[ToolNode - ferramentas MCP]
    MCP_TOOLS <-->|STDIO| MCP_SERVER[FastMCP local]
    MCP_TOOLS --> ORCH
```

O input guard verifica localmente se a mensagem contém linguagem inadequada;
mensagens sobre outros assuntos seguem para o agente, que responde conforme o
prompt de sistema. O orquestrador pode chamar pesquisa de passagens, cálculo de
CPM e geração do PDF. As conversas do LangGraph usam `MemorySaver` em memória
do processo; esse estado não é armazenado no banco de dados.

## Banco de dados

O banco de dados externo é o **Supabase**. Quando `SUPABASE_URL` e
`SUPABASE_KEY` estão configuradas, a API grava as mensagens do usuário e do
assistente na tabela `chat_history`. Sem essas variáveis, a persistência de
histórico fica desativada. O `MemorySaver` do LangGraph é independente do
Supabase: mantém checkpoints apenas na memória do processo da API e perde esse
estado quando o processo reinicia. Os PDFs também não são gravados no banco;
ficam no diretório de arquivos configurado para a API.

## Fluxo de uma conversa

1. O Streamlit cria um `session_id` e envia `POST /api/v1/chat`.
2. FastAPI valida o corpo (`session_id` e `message`) e invoca o grafo com o
   `thread_id` correspondente.
3. O input guard verifica se a mensagem contém linguagem inadequada.
4. O orquestrador responde ou solicita uma ferramenta.
5. O `ToolNode` executa a ferramenta e devolve o resultado ao orquestrador.
6. FastAPI coleta resposta, ferramentas acionadas e nomes de modelos.
7. Se um PDF foi gerado, a API inclui `pdf_filename` apenas se encontrar o
   arquivo no diretório configurado.
8. A API retorna JSON e agenda o armazenamento da pergunta e resposta no
   Supabase, quando `SUPABASE_URL` e `SUPABASE_KEY` estão configuradas.
9. O Streamlit apresenta a resposta, metadados e botão de download.

## Ferramentas

| Ferramenta | Comportamento |
|---|---|
| `pesquisar_passagens_web` | Consulta Google Flights pela SerpAPI. Espera códigos IATA de três letras e normaliza datas para `YYYY-MM-DD`. |
| `calcular_viabilidade_milhas` | Calcula custo por mil milhas e compara com a referência codificada de R$ 17,50. |
| `gerar_pdf_roteiro` | Cria o PDF formatado por `pdf_generator.py`, retornando o nome do arquivo para a API. |

As mesmas funções centrais são usadas em ambos os modos. No modo MCP, o
servidor iniciado por `mcp_client.py` expõe as ferramentas pelo transporte
STDIO; no modo padrão, o `ToolNode` executa as ferramentas do próprio backend.

## LLM e fallback

`chat_model.py` centraliza a criação de modelos:

1. Se `OPENAI_API_KEY` estiver definida, configura OpenAI `gpt-4o-mini`.
2. Se `GROQ_API_KEY` estiver definida, registra Groq `openai/gpt-oss-120b` como
   fallback.
3. Exige pelo menos uma das chaves. Sem ambas, a inicialização do modelo falha.

Quando as duas estão configuradas, falhas da chamada OpenAI podem fazer o
LangChain tentar o fallback Groq. Configure as chaves nos ambientes da API;
elas não são necessárias no Streamlit.

## PDFs e download

O gerador salva arquivos em `WAYFINDER_PDF_DIR` ou, por padrão,
`generated_pdfs/` na raiz do projeto. Nomes de arquivo incluem um identificador
aleatório para evitar colisões.

`GET /api/v1/files/pdfs/{filename}` valida o padrão do nome e serve o arquivo
como `application/pdf`. O Streamlit busca esse endpoint do lado do servidor e
entrega os bytes por `st.download_button`; assim, o navegador do usuário não
precisa acessar diretamente o serviço da API.

Em produção, o diretório padrão pode ser efêmero. Configure um disco
persistente no serviço que executa a API e aponte `WAYFINDER_PDF_DIR` para o
caminho montado. A configuração de diretório é lida quando o módulo do
gerador é importado, portanto deve estar definida antes de iniciar a API.

## Endpoints HTTP

| Método | Rota | Uso |
|---|---|---|
| `GET` | `/api/v1/health` | Health check |
| `POST` | `/api/v1/chat` | Processa a mensagem e retorna `response`, `tool_calls_executed`, `models_used` e opcionalmente `pdf_filename` |
| `GET` | `/api/v1/files/pdfs/{filename}` | Baixa um PDF gerado pelo serviço da API |

## Variáveis de ambiente

| Variável | Serviço | Uso |
|---|---|---|
| `OPENAI_API_KEY` | API | Acesso ao modelo OpenAI principal |
| `GROQ_API_KEY` | API | Provedor de fallback Groq |
| `SERPAPI_API_KEY` | API/MCP | Consulta de passagens |
| `USE_MCP` | API | Seleciona o grafo MCP quando o valor é `true` |
| `WAYFINDER_API_URL` | Streamlit | URL da API, incluindo `/api/v1` |
| `WAYFINDER_PDF_DIR` | API e processo MCP filho | Diretório compartilhado onde os PDFs são gravados e lidos |
| `SUPABASE_URL` | API | Ativa a persistência de histórico quando configurada junto à chave |
| `SUPABASE_KEY` | API | Chave de acesso ao Supabase |

## Deploy e URLs

Os serviços estão publicados nos endereços abaixo:

| Serviço | Plataforma | URL |
|---|---|---|
| Frontend | Streamlit Community Cloud | [wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app](https://wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app/) |
| API | Render | [wayfinder-ai-8itk.onrender.com](https://wayfinder-ai-8itk.onrender.com) |
| Health check | Render | [GET /api/v1/health](https://wayfinder-ai-8itk.onrender.com/api/v1/health) |

No serviço Streamlit, configure `WAYFINDER_API_URL` como
`https://wayfinder-ai-8itk.onrender.com/api/v1`. Configure chaves de provedores
como secrets do serviço. Se os PDFs precisarem sobreviver a deploys/reinícios,
configure armazenamento persistente na API. Configure o mesmo
`WAYFINDER_PDF_DIR` no processo da API e no processo MCP filho; o cliente MCP
herda o ambiente da API.

## Estrutura relevante

```text
api/
  adapters/http/routes.py          # Endpoints de chat, health e download
  adapters/http/schemas.py         # Contratos JSON da API
  adapters/supabase_repo.py        # Persistência opcional do histórico
  application/agents/chat_model.py # Factory OpenAI/Groq
  application/agents/graph.py      # Grafo com ferramentas locais
  application/agents/graph_mcp.py  # Grafo com ferramentas MCP
  application/agents/mcp_client.py # Cliente MCP por STDIO
  application/agents/tools.py      # Ferramentas de viagem
  application/agents/pdf_generator.py # Layout e armazenamento PDF
mcp_server/server.py              # Servidor FastMCP
streamlit_app/app.py              # Chat e botão de download
streamlit_app/utils.py            # Chamadas HTTP do frontend
```

---

<a name="architecture-en"></a>
# Architecture (EN)

> 🇧🇷 *A versão em português está [acima](#arquitetura).*

## Overview

The system explicitly separates the **Streamlit frontend**, **FastAPI
backend**, **LangGraph agent**, and **Supabase database**. Streamlit calls the
API over HTTP; the API orchestrates the agent and, when configured, persists
chat history in Supabase. The API selects either the local graph or the graph
that loads tools through MCP, based on `USE_MCP`. The Streamlit application
and API are deployed in production.

```mermaid
flowchart TD
    U([User]) -->|Chat| UI[Streamlit]
    UI -->|POST /api/v1/chat| API[FastAPI]
    API -->|USE_MCP=false| LOCAL[Local LangGraph]
    API -->|USE_MCP=true| GRAPH_MCP[MCP LangGraph]

    LOCAL --> GUARD[Input guard - Regex]
    GRAPH_MCP --> GUARD
    GUARD -->|Profanity detected| REFUSAL[Refusal]
    GUARD -->|Approved| ORCH[Orchestrator]
    REFUSAL --> API

    ORCH --> MODEL[OpenAI gpt-4o-mini]
    MODEL --> ORCH
    MODEL -->|Fallback| GROQ[Groq openai/gpt-oss-120b]
    GROQ --> ORCH

    ORCH -->|Local tools| LOCAL_TOOLS[Local ToolNode]
    ORCH -->|MCP tools| MCP_CLIENT[MCP client]
    MCP_CLIENT <-->|STDIO| MCP_SERVER[Local FastMCP]
    LOCAL_TOOLS -->|Flight search| FLIGHTS[SerpAPI / Google Flights]
    MCP_SERVER -->|Flight search| FLIGHTS
    LOCAL_TOOLS -->|Calculate CPM| CPM[Miles calculation]
    MCP_SERVER -->|Calculate CPM| CPM
    LOCAL_TOOLS -->|Generate PDF| PDF_DIR[(PDFs on API disk)]
    MCP_SERVER -->|Generate PDF| PDF_DIR
    LOCAL_TOOLS --> ORCH
    MCP_CLIENT --> ORCH

    ORCH -->|Final answer| API
    API -.->|Optional background writes| DB[(Supabase / PostgreSQL)]
    UI -->|"GET /api/v1/files/pdfs/{filename}"| API
    API -->|Reads PDF| PDF_DIR
    API -->|Answer and download| UI
```

## Agent graph

The main graph (`graph.py`) and MCP variant (`graph_mcp.py`) share the same
validation, orchestration, and tool-use pattern:

```mermaid
flowchart TD
    START([START]) --> MODE{USE_MCP?}
    MODE -->|No| LOCAL_GRAPH[Local LangGraph]
    MODE -->|Yes| MCP_GRAPH[MCP LangGraph]
    LOCAL_GRAPH --> GUARD
    MCP_GRAPH --> GUARD
    GUARD{Profanity detected?}
    GUARD -->|Yes| REFUSAL[Inappropriate language refusal]
    REFUSAL --> END([END])
    GUARD -->|No| ORCH[Orchestrator]
    ORCH -->|Final answer| END
    ORCH -->|Local tool call| LOCAL_TOOLS[ToolNode - local tools]
    LOCAL_TOOLS --> ORCH
    ORCH -->|MCP tool call| MCP_TOOLS[ToolNode - MCP tools]
    MCP_TOOLS <-->|STDIO| MCP_SERVER[Local FastMCP]
    MCP_TOOLS --> ORCH
```

The input guard checks locally whether the message contains inappropriate
language; messages about other topics proceed to the agent, which responds
according to the system prompt. The orchestrator may call flight search, CPM
calculation, and PDF generation tools. LangGraph conversation state uses an
in-process `MemorySaver`; this state is not stored in the database.

## Database

The external database is **Supabase**. When `SUPABASE_URL` and `SUPABASE_KEY`
are configured, the API writes user and assistant messages to the
`chat_history` table. Without these variables, chat-history persistence is
disabled. LangGraph's `MemorySaver` is separate from Supabase: it keeps
checkpoints only in the API process memory, and that state is lost when the
process restarts. PDFs are not stored in the database; they remain in the
configured API file directory.

## Conversation flow

1. Streamlit creates a `session_id` and sends `POST /api/v1/chat`.
2. FastAPI validates the body (`session_id` and `message`) and invokes the
   graph with the corresponding `thread_id`.
3. The input guard checks whether the message contains inappropriate language.
4. The orchestrator responds or requests a tool.
5. `ToolNode` executes the tool and returns its result to the orchestrator.
6. FastAPI collects the response, executed tools, and model names.
7. If a PDF was generated, the API includes `pdf_filename` only if it finds the
   file in the configured directory.
8. The API returns JSON and schedules the user/assistant exchange to be stored
   in Supabase when `SUPABASE_URL` and `SUPABASE_KEY` are configured.
9. Streamlit displays the answer, metadata, and download button.

## Tools

| Tool | Behavior |
|---|---|
| `pesquisar_passagens_web` | Queries Google Flights through SerpAPI. Expects three-letter IATA airport codes and normalizes dates to `YYYY-MM-DD`. |
| `calcular_viabilidade_milhas` | Calculates cost per thousand miles and compares it with the hard-coded R$ 17.50 reference. |
| `gerar_pdf_roteiro` | Creates a formatted PDF through `pdf_generator.py` and returns the filename to the API. |

Both modes use the same core functions. In MCP mode, the server started by
`mcp_client.py` exposes tools over STDIO; by default, `ToolNode` executes the
backend's local tools.

## LLM and fallback

`chat_model.py` centralizes model creation:

1. If `OPENAI_API_KEY` is set, it configures OpenAI `gpt-4o-mini`.
2. If `GROQ_API_KEY` is set, it registers Groq `openai/gpt-oss-120b` as a
   fallback.
3. At least one key is required. Model initialization fails if neither is set.

When both are configured, failures from OpenAI calls may cause LangChain to
try the Groq fallback. Configure these keys in the API environment; they are
not required by Streamlit.

## PDFs and downloads

The generator stores files in `WAYFINDER_PDF_DIR`, or by default in
`generated_pdfs/` at the project root. Filenames contain a random identifier
to avoid collisions.

`GET /api/v1/files/pdfs/{filename}` validates the filename pattern and serves
the file as `application/pdf`. Streamlit fetches this endpoint server-side and
passes the bytes to `st.download_button`; the user's browser does not need to
access the API service directly.

In production, the default directory may be ephemeral. Configure a persistent
disk on the API service and set `WAYFINDER_PDF_DIR` to its mount path. The
directory setting is read when the generator module is imported, so it must be
set before starting the API.

## HTTP endpoints

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Health check |
| `POST` | `/api/v1/chat` | Processes a message and returns `response`, `tool_calls_executed`, `models_used`, and optional `pdf_filename` |
| `GET` | `/api/v1/files/pdfs/{filename}` | Downloads a PDF generated by the API service |

## Environment variables

| Variable | Service | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | API | Access to the primary OpenAI model |
| `GROQ_API_KEY` | API | Groq fallback provider |
| `SERPAPI_API_KEY` | API/MCP | Flight search |
| `USE_MCP` | API | Selects the MCP graph when set to `true` |
| `WAYFINDER_API_URL` | Streamlit | API URL, including `/api/v1` |
| `WAYFINDER_PDF_DIR` | API and MCP child process | Shared directory where PDFs are written and read |
| `SUPABASE_URL` | API | Enables history persistence when configured with the key |
| `SUPABASE_KEY` | API | Supabase access key |

## Deployment and URLs

The services are published at the following URLs:

| Service | Platform | URL |
|---|---|---|
| Frontend | Streamlit Community Cloud | [wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app](https://wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app/) |
| API | Render | [wayfinder-ai-8itk.onrender.com](https://wayfinder-ai-8itk.onrender.com) |
| Health check | Render | [GET /api/v1/health](https://wayfinder-ai-8itk.onrender.com/api/v1/health) |

Set `WAYFINDER_API_URL` to `https://wayfinder-ai-8itk.onrender.com/api/v1` in
the Streamlit service. Configure provider keys as service secrets. If PDFs
must survive deploys/restarts, configure persistent storage on the API. Set the
same `WAYFINDER_PDF_DIR` for the API and MCP child process; the MCP client
inherits the API process environment.

## Relevant project structure

```text
api/
  adapters/http/routes.py          # Chat, health, and download endpoints
  adapters/http/schemas.py         # API JSON contracts
  adapters/supabase_repo.py        # Optional history persistence
  application/agents/chat_model.py # OpenAI/Groq factory
  application/agents/graph.py      # Graph with local tools
  application/agents/graph_mcp.py  # Graph with MCP tools
  application/agents/mcp_client.py # STDIO MCP client
  application/agents/tools.py      # Travel tools
  application/agents/pdf_generator.py # PDF layout and storage
mcp_server/server.py              # FastMCP server
streamlit_app/app.py              # Chat and download button
streamlit_app/utils.py            # Frontend HTTP calls
```
