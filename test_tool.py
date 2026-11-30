import os
from dotenv import load_dotenv

# Carrega as variáveis do .env
load_dotenv()

print("Chave SerpAPI presente?:", bool(os.getenv("SERPAPI_API_KEY")))

# Importa a sua função/tool de pesquisa (ajuste o caminho de import se necessário)
from api.application.agents.tools import pesquisar_passagens_web

# Teste direto da função
try:
    resultado = pesquisar_passagens_web.invoke({
        "origem": "GRU",
        "destino": "IGU",
        "data_ida": "2027-03-10",
        "data_volta": "2027-03-20"
    })
    print("\n--- RESPOSTA DA TOOL ---")
    print(resultado)
except Exception as e:
    print("\n--- ERRO NA EXECUÇÃO ---")
    print(e)