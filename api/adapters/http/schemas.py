#Define as estruturas de dados para requisição e resposta do endpoint HTTP.

#HTTP: Um endpoint HTTP é uma URL específica em um servidor web que aceita requisições HTTP (como GET, POST, PUT, DELETE) e retorna respostas. Ele serve como ponto de entrada para interações entre clientes (como navegadores ou aplicativos) e o servidor, permitindo a troca de dados e a execução de operações.
# Descreva q que é GET, POST, PUT, DELETE comparando com SQL
# GET: Recupera dados do servidor, semelhante a uma consulta SELECT em SQL.
# POST: Envia dados para o servidor para criar um novo recurso, semelhante a uma instrução INSERT em SQL.
# PUT: Atualiza um recurso existente no servidor, semelhante a uma instrução UPDATE em SQL
# DELETE: Remove um recurso do servidor, semelhante a uma instrução DELETE em SQL.

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

# BaseModel é uma classe base fornecida pelo Pydantic, uma biblioteca de validação de dados em Python. Ele permite a criação de modelos de dados com validação automática, conversão de tipos e documentação. Ao herdar de BaseModel, você pode definir atributos com tipos específicos, fornecer valores padrão e adicionar validações personalizadas, garantindo que os dados sejam consistentes e corretos ao serem instanciados.
class ChatRequest(BaseModel):
    session_id: str = Field(
        ...,
        example="sessao-123",
        description="Identificador único da conversa",
    )
    message: str = Field(
        ...,
        min_length=1,
        max_length=4000,
        example="Vale a pena pagar R$ 850 ou usar 32.000 milhas?",
        description="Mensagem enviada pelo usuário",
    )

class ChatResponse(BaseModel):
    session_id: str
    response: str
    tool_calls_executed: List[str] = Field(default_factory=list, description="Lista de ferramentas acionadas pelo agente")
    models_used: List[str] = Field(default_factory=list, description="Modelos usados para gerar a resposta")
    pdf_filename: Optional[str] = Field(default=None, description="Nome do PDF gerado para download")

class HealthCheckResponse(BaseModel):
    status: str
    version: str