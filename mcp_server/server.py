import os
from typing import Optional

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from api.application.agents.tools import _pesquisar_passagens_web as pesquisar_passagens_web_impl

load_dotenv()

# Instância do servidor FastMCP
mcp = FastMCP("Wayfinder-Tools-Server")


@mcp.tool()
def pesquisar_passagens_web(
    origem: str,
    destino: str,
    data_ida: str,
    data_volta: Optional[str] = None,
) -> str:
    """Pesquisa passagens aéreas no Google Flights via SerpAPI.

    Args:
        origem: Código IATA de aeroporto com 3 letras (ex.: GRU para São Paulo).
        destino: Código IATA de aeroporto com 3 letras (ex.: MAD para Madrid).
        data_ida: Data de ida em YYYY-MM-DD ou DD/MM/YYYY.
        data_volta: Data de volta opcional em YYYY-MM-DD ou DD/MM/YYYY.
    """
    return pesquisar_passagens_web_impl(origem, destino, data_ida, data_volta)

@mcp.tool()
def calcular_viabilidade_milhas(preco_dinheiro: float, quantidade_milhas: int, taxas_embarque: float = 0.0) -> str:
    """Calcula o CPM (Custo por Milha) e avalia a viabilidade financeira do resgate com milhas."""
    if quantidade_milhas <= 0:
        return "Erro: Quantidade de milhas deve ser maior que zero."

    valor_milhas_bruto = preco_dinheiro - taxas_embarque
    if valor_milhas_bruto <= 0:
        return "Descontando as taxas de embarque, a passagem em dinheiro sai mais barata ou igual. Não compensa usar milhas."

    cpm = (valor_milhas_bruto / quantidade_milhas) * 1000

    # CPM de referência médio de mercado (R$ 17,50 a R$ 20,00 por 1.000 milhas)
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

@mcp.tool()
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


if __name__ == "__main__":
    # Inicia o servidor MCP via STDIO (canal padrão de comunicação do MCP)
    mcp.run()