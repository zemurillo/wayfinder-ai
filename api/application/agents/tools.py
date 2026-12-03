import os
from typing import Optional

from langchain_core.tools import tool
from serpapi import GoogleSearch
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


@tool
def pesquisar_passagens_web(
    origem: str,
    destino: str,
    data_ida: str,
    data_volta: Optional[str] = None,
) -> str:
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

@tool
def calcular_viabilidade_milhas(preco_dinheiro: float, quantidade_milhas: int, taxas_embarque: float = 0.0) -> str:
    """
    Calcula o CPM (Custo por Milha) e avalia a viabilidade financeira do resgate com milhas.
    
    Args:
        preco_dinheiro: Valor total da passagem pagando em dinheiro (BRL).
        quantidade_milhas: Quantidade total de milhas exigida para o resgate.
        taxas_embarque: Valor pago em dinheiro referente às taxas de embarque/aeroportuárias.
    """
    if quantidade_milhas <= 0:
        return "Erro: Quantidade de milhas deve ser maior que zero."

    valor_milhas_bruto = preco_dinheiro - taxas_embarque
    if valor_milhas_bruto <= 0:
        return "Descontando as taxas de embarque, a passagem em dinheiro sai mais barata ou igual. Não compensa usar milhas."

    cpm = (valor_milhas_bruto / quantidade_milhas) * 1000
    cpm_referencia = 17.50

    if cpm >= cpm_referencia:
        recomendacao = "VIÁVEL! O valor gerado por mil milhas está acima do custo médio de mercado."
    else:
        recomendacao = "NÃO VIÁVEL! É mais rentável pagar em dinheiro ou guardar as milhas para outra emissão."

    return (
        f"--- Análise de CPM ---\n"
        f"• Valor em Dinheiro: R$ {preco_dinheiro:.2f}\n"
        f"• Taxas de Embarque: R$ {taxas_embarque:.2f}\n"
        f"• Milhas Exigidas: {quantidade_milhas:,}\n"
        f"• CPM (Custo por Milha): R$ {cpm:.2f} por 1.000 milhas\n"
        f"• Parecer: {recomendacao}"
    )


@tool
def gerar_pdf_roteiro(destino: str, dias: int, conteudo_roteiro: str) -> str:
    """Gera um arquivo PDF formatado com o roteiro de viagem detalhado."""
    try:
        output_dir = os.path.join(os.getcwd(), "generated_pdfs")
        os.makedirs(output_dir, exist_ok=True)
        
        nome_arquivo = f"Roteiro_{destino.replace(' ', '_')}_{dias}dias.pdf"
        filepath = os.path.join(output_dir, nome_arquivo)
        
        doc = SimpleDocTemplate(
            filepath,
            pagesize=letter,
            rightMargin=40, leftMargin=40,
            topMargin=40, bottomMargin=40
        )
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#1E3A8A'),
            spaceAfter=15
        )
        body_style = ParagraphStyle(
            'BodyStyle',
            parent=styles['BodyText'],
            fontSize=10,
            leading=14,
            spaceAfter=8
        )
        
        story = [
            Paragraph(f"✈️ Roteiro Exclusivo: {destino} ({dias} dias)", title_style),
            Spacer(1, 10)
        ]
        
        for linha in conteudo_roteiro.split("\n"):
            if linha.strip():
                texto_fmt = linha.replace("**", "<b>", 1).replace("**", "</b>", 1)
                story.append(Paragraph(texto_fmt, body_style))
            else:
                story.append(Spacer(1, 4))
                
        doc.build(story)
        return f"PDF gerado com sucesso! Caminho: {filepath}"
    
    except Exception as e:
        return f"Erro ao gerar PDF: {str(e)}"