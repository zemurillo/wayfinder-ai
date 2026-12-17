# Wayfinder AI

> 🇬🇧 *An English version of this README is available [below](#wayfinder-ai-en).*

🔗 **Aplicação em produção:** https://wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app/

🔗 **API em produção:** https://wayfinder-ai-8itk.onrender.com

Assistente de viagens e milhas que combina chat, pesquisa de voos, cálculos de
viabilidade de resgates e geração de roteiros em PDF. A interface Streamlit
conversa com uma API FastAPI; a API orquestra as chamadas de LLM e ferramentas
por meio de um grafo LangGraph.

## Arquitetura

Veja [docs/arquitetura.md](docs/arquitetura.md) para os diagramas da arquitetura
e do grafo, o fluxo de requisições e as decisões de implementação.

## Stack

Python · Streamlit · FastAPI · LangGraph · LangChain · OpenAI `gpt-4o-mini`
(com fallback para Groq `openai/gpt-oss-120b`) · SerpAPI/Google Flights ·
ReportLab · Supabase opcional

## Status

✅ Aplicação e API em produção. Os links públicos acima apontam para os serviços
implantados. A disponibilidade dos PDFs após reinícios depende da configuração
de armazenamento persistente na API.

## Como rodar localmente

Requisitos: Python compatível com as dependências em `requirements.txt` e
chaves de API para o modelo e as ferramentas que deseja usar.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configure as variáveis de ambiente em `.env` na raiz do projeto ou no ambiente
do sistema. Não compartilhe nem versione esse arquivo.

Suba a API e o frontend em terminais separados:

```powershell
# Terminal 1 — API
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Streamlit
streamlit run streamlit_app/app.py
```

Por padrão, a API usa as ferramentas locais. Para usar o servidor MCP local,
configure `USE_MCP=true` **antes de iniciar a API**.

## Configuração

| Variável | Obrigatória | Descrição |
|---|---:|---|
| `OPENAI_API_KEY` | Uma chave de LLM | Chave OpenAI; `gpt-4o-mini` é o provedor principal |
| `GROQ_API_KEY` | Uma chave de LLM | Chave Groq; `openai/gpt-oss-120b` é usada como fallback |
| `SERPAPI_API_KEY` | Para pesquisar voos | Chave SerpAPI usada pela ferramenta Google Flights |
| `USE_MCP` | Não | Use `true` para carregar ferramentas via servidor MCP local; padrão `false` |
| `WAYFINDER_API_URL` | Não | URL base da API usada pelo Streamlit, incluindo `/api/v1`; padrão `http://127.0.0.1:8000/api/v1` |
| `WAYFINDER_PDF_DIR` | Não | Diretório de saída dos PDFs; padrão `<raiz-do-projeto>/generated_pdfs` |
| `SUPABASE_URL` | Não | URL do projeto Supabase; sem ela, histórico não é persistido |
| `SUPABASE_KEY` | Não | Chave do Supabase correspondente a `SUPABASE_URL` |

As chaves OpenAI e Groq são verificadas na inicialização. Configure ao menos
uma. Para ter fallback de provedor, configure ambas.

## Endpoints da API

| Método | Caminho | Descrição |
|---|---|---|
| `GET` | `/api/v1/health` | Verifica se a API está ativa |
| `POST` | `/api/v1/chat` | Envia uma mensagem e retorna resposta, ferramentas, modelos e, quando aplicável, o nome do PDF |
| `GET` | `/api/v1/files/pdfs/{filename}` | Baixa um PDF previamente gerado |

Exemplo de corpo para `POST /api/v1/chat`:

```json
{
  "session_id": "sessao-exemplo",
  "message": "Monte um roteiro de 3 dias para Madrid e gere o PDF."
}
```

## Deploy e links

O Streamlit acessa a API pelo valor de `WAYFINDER_API_URL`. Em produção,
configure-o como `https://wayfinder-ai-8itk.onrender.com/api/v1`.

| Serviço | Plataforma | URL pública |
|---|---|---|
| Frontend | Streamlit Community Cloud | [wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app](https://wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app/) |
| API | Render | [wayfinder-ai-8itk.onrender.com](https://wayfinder-ai-8itk.onrender.com) |
| Health check | Render | [GET /api/v1/health](https://wayfinder-ai-8itk.onrender.com/api/v1/health) |

Os PDFs são gravados no disco do serviço da API. Em plataformas com disco
efêmero, os arquivos podem desaparecer após reinícios ou novos deploys. Para
mantê-los disponíveis, monte armazenamento persistente no serviço da API e
configure `WAYFINDER_PDF_DIR` para o caminho montado. A API e o Streamlit não
precisam compartilhar o disco: o Streamlit baixa o arquivo pela API.

Configure chaves e URLs nos painéis dos serviços de deploy, nunca no código
nem em commits.

## Estrutura do projeto

```text
api/
  adapters/http/       # Rotas FastAPI e schemas HTTP
  application/agents/  # Grafos, prompts, ferramentas, LLM e geração de PDF
  domain/              # Modelos e regras de domínio
  ports/               # Interfaces da aplicação
mcp_server/            # Servidor local FastMCP
streamlit_app/         # Interface de chat e download de PDFs
docs/                  # Documentação da arquitetura
```

---

<a name="wayfinder-ai-en"></a>
# Wayfinder AI (EN)

> 🇧🇷 *A versão em português está [acima](#wayfinder-ai).*

🔗 **Production app:** https://wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app/

🔗 **Production API:** https://wayfinder-ai-8itk.onrender.com

A travel and miles assistant combining chat, flight search, award-redemption
value calculations, and PDF itinerary generation. The Streamlit UI talks to a
FastAPI backend; the API orchestrates LLM and tool calls through a LangGraph.

## Architecture

See [docs/arquitetura.md](docs/arquitetura.md) for architecture and graph
diagrams, request flows, and implementation decisions.

## Stack

Python · Streamlit · FastAPI · LangGraph · LangChain · OpenAI `gpt-4o-mini`
(fallback to Groq `openai/gpt-oss-120b`) · SerpAPI/Google Flights · ReportLab ·
optional Supabase

## Status

✅ Application and API are in production. The public links above point to the
deployed services. PDF availability after restarts depends on persistent
storage being configured on the API service.

## Running locally

Requirements: a Python version compatible with `requirements.txt` and API keys
for the model and tools you want to use.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set environment variables in a `.env` file at the project root or in the
system environment. Do not share or commit that file.

Run the API and frontend in separate terminals:

```powershell
# Terminal 1 — API
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Streamlit
streamlit run streamlit_app/app.py
```

The API uses local tools by default. To use the local MCP server, set
`USE_MCP=true` **before starting the API**.

## Configuration

| Variable | Required | Description |
|---|---:|---|
| `OPENAI_API_KEY` | One LLM key | OpenAI key; `gpt-4o-mini` is the primary provider |
| `GROQ_API_KEY` | One LLM key | Groq key; `openai/gpt-oss-120b` is used as fallback |
| `SERPAPI_API_KEY` | For flight search | SerpAPI key used by the Google Flights tool |
| `USE_MCP` | No | Set to `true` to load tools through the local MCP server; defaults to `false` |
| `WAYFINDER_API_URL` | No | API base URL used by Streamlit, including `/api/v1`; defaults to `http://127.0.0.1:8000/api/v1` |
| `WAYFINDER_PDF_DIR` | No | PDF output directory; defaults to `<project-root>/generated_pdfs` |
| `SUPABASE_URL` | No | Supabase project URL; without it, chat history is not persisted |
| `SUPABASE_KEY` | No | Supabase key corresponding to `SUPABASE_URL` |

OpenAI and Groq keys are checked at startup. Configure at least one. Configure
both to enable provider fallback.

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Checks whether the API is online |
| `POST` | `/api/v1/chat` | Sends a message and returns the response, tools, models, and, when applicable, the PDF filename |
| `GET` | `/api/v1/files/pdfs/{filename}` | Downloads a previously generated PDF |

Example request body for `POST /api/v1/chat`:

```json
{
  "session_id": "example-session",
  "message": "Create a 3-day Madrid itinerary and generate the PDF."
}
```

## Deployment and links

Streamlit reaches the API through `WAYFINDER_API_URL`. In production, set it
to `https://wayfinder-ai-8itk.onrender.com/api/v1`.

| Service | Platform | Public URL |
|---|---|---|
| Frontend | Streamlit Community Cloud | [wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app](https://wayfinder-ai-jhacdalvujmnsfffelzgkj.streamlit.app/) |
| API | Render | [wayfinder-ai-8itk.onrender.com](https://wayfinder-ai-8itk.onrender.com) |
| Health check | Render | [GET /api/v1/health](https://wayfinder-ai-8itk.onrender.com/api/v1/health) |

PDFs are stored on the API service's disk. On platforms with ephemeral disks,
files can disappear after restarts or new deployments. To preserve them, mount
persistent storage on the API service and set `WAYFINDER_PDF_DIR` to the mount
path. API and Streamlit do not need to share a disk: Streamlit downloads the
file through the API.

Set keys and URLs in the deployment service dashboards, never in source code or
commits.

## Project structure

```text
api/
  adapters/http/       # FastAPI routes and HTTP schemas
  application/agents/  # Graphs, prompts, tools, LLM, and PDF generation
  domain/              # Domain models and rules
  ports/               # Application interfaces
mcp_server/            # Local FastMCP server
streamlit_app/         # Chat UI and PDF downloads
docs/                  # Architecture documentation
```
