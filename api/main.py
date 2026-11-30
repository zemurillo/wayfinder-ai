
import os
from fastapi import FastAPI
from dotenv import load_dotenv
# Importa o conjunto de rotas HTTP da camada de adapters da API.
from api.adapters.http.routes import router

# Carrega as variáveis de configuração definidas no arquivo .env.
load_dotenv()

# Cria a instância principal da aplicação FastAPI e define seus metadados.
app = FastAPI(
    title="Wayfinder AI - API",
    description="Backend Hexagonal com FastAPI e LangGraph Multiagente para viagens e milhas",
    version="1.0.0"
)

# Expõe as rotas importadas da camada de adapters no prefixo da versão da API.
app.include_router(router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    # Inicia o servidor local da API quando este arquivo é executado diretamente.
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)