import os
from langchain_core.tools import tool
from serpapi import GoogleSearch

@tool
def pesquisar_passagens_web(origem: str, destino: str, data_ida: str, data_volta: str = None) -> str:
    """
    Pesquisa preços reais de passagens aéreas no Google Flights usando SerpAPI.
    
    Args:
        origem: Código IATA de origem (ex: 'GRU', 'CGH')
        destino: Código IATA de destino (ex: 'IGU', 'SDU')
        data_ida: Data de ida no formato YYYY-MM-DD
        data_volta: Data de volta opcional no formato YYYY-MM-DD
    """
    try:
        api_key = os.getenv("SERPAPI_API_KEY")
        if not api_key:
            return "Erro: SERPAPI_API_KEY não configurada no ambiente."

        # Parâmetros estruturados para o Google Flights Engine
        params = {
            "engine": "google_flights",
            "departure_id": origem,
            "arrival_id": destino,
            "outbound_date": data_ida,
            "currency": "BRL",
            "hl": "pt-br",
            "api_key": api_key
        }

        if data_volta:
            params["return_date"] = data_volta
            params["type"] = "1"  # 1 = Ida e Volta (Round trip)
        else:
            params["type"] = "2"  # 2 = Somente Ida (One way)

        search = GoogleSearch(params)
        results = search.get_dict()

        # Extrai os melhores voos (best_flights) ou outros voos (other_flights)
        flights_data = results.get("best_flights", []) or results.get("other_flights", [])

        if not flights_data:
            return f"Nenhum voo encontrado para a rota {origem} -> {destino} nas datas informadas."

        resumo_voos = []
        for flight in flights_data[:3]:  # Pega os 3 primeiros resultados
            preco = flight.get("price", "N/A")
            airline = flight.get("flights", [{}])[0].get("airline", "Companhia desconhecida")
            duration = flight.get("total_duration", "N/A")
            resumo_voos.append(f"- {airline}: R$ {preco} (Duração: {duration} min)")

        return f"Cotações encontradas para {origem} -> {destino}:\n" + "\n".join(resumo_voos)

    except Exception as e:
        return f"Erro ao realizar busca de voos: {str(e)}"