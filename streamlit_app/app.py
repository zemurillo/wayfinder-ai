import uuid
import requests
import streamlit as st
from utils import (
    baixar_pdf_api,
    enviar_mensagem_api,
    extrair_nome_pdf,
    limpar_link_pdf,
)

# Configuração da Página
st.set_page_config(
    page_title="Wayfinder AI - Assistente de Viagens & Milhas",
    page_icon="✈️",
    layout="wide"
)

# Estilização básica e título
st.title("✈️ Wayfinder AI")
st.caption("Assistente autônomo para cotação de voos e cálculo de viabilidade de milhas")

# 1. Gerenciamento do Estado da Sessão (session_id único)
if "session_id" not in st.session_state:
    st.session_state.session_id = f"sessao-{uuid.uuid4().hex[:8]}"

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Olá! Sou o Wayfinder AI. Como posso ajudar com sua viagem hoje?"}
    ]

if "pdf_downloads" not in st.session_state:
    st.session_state.pdf_downloads = {}


def renderizar_download_pdf(filename: str) -> None:
    if filename not in st.session_state.pdf_downloads:
        try:
            st.session_state.pdf_downloads[filename] = baixar_pdf_api(filename)
        except requests.exceptions.RequestException as exc:
            st.error(f"Não foi possível obter o PDF pela API: {exc}")
            return

    st.download_button(
        "⬇️ Baixar roteiro em PDF",
        data=st.session_state.pdf_downloads[filename],
        file_name=filename,
        mime="application/pdf",
        key=f"download-{filename}",
    )


# 2. Barra Lateral (Sidebar) com Informações de Controle
with st.sidebar:
    st.header("⚙️ Painel de Controle")
    st.write(f"**Sessão Ativa:** `{st.session_state.session_id}`")
    
    if st.button("🔄 Nova Conversa"):
        st.session_state.session_id = f"sessao-{uuid.uuid4().hex[:8]}"
        st.session_state.messages = [
            {"role": "assistant", "content": "Nova sessão iniciada. Para onde você deseja ir?"}
        ]
        st.rerun()

    st.markdown("---")
    st.markdown("### 🛠️ Capacidades do Agente")
    st.markdown("- 🔍 **Pesquisa na Web:** Voos em tempo real via SerpAPI")
    st.markdown("- 🧮 **Cálculo de CPM:** Avaliação matemática se vale usar milhas")

# 3. Exibição do Histórico de Mensagens no Chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(limpar_link_pdf(msg["content"]))
        # Exibe badges visuais se ferramentas foram acionadas nessa mensagem
        if "tools" in msg and msg["tools"]:
            st.caption(f"🛠️ *Ferramentas utilizadas:* {', '.join([f'`{t}`' for t in msg['tools']])}")
        if msg.get("models_used"):
            st.caption(f"🤖 *Modelo utilizado:* {', '.join([f'`{model}`' for model in msg['models_used']])}")
        pdf_filename = msg.get("pdf_filename") or extrair_nome_pdf(msg["content"])
        if pdf_filename:
            renderizar_download_pdf(pdf_filename)

# 4. Input do Usuário
if prompt := st.chat_input("Ex: Vale a pena pagar R$ 900 ou usar 35.000 milhas + R$ 100 de taxa de GRU para IGU?"):
    # Exibe a pergunta na tela imediatamente
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Processa a resposta chamando a API FastAPI
    with st.chat_message("assistant"):
        with st.spinner("Wayfinder AI está consultando cotações e calculando viabilidade..."):
            dados_resposta = enviar_mensagem_api(
                session_id=st.session_state.session_id,
                message=prompt
            )

            texto_resposta = dados_resposta.get("response", "Sem resposta.")
            tools_rodadas = dados_resposta.get("tool_calls_executed", [])
            modelos_usados = dados_resposta.get("models_used", [])
            pdf_filename = (
                dados_resposta.get("pdf_filename")
                or extrair_nome_pdf(texto_resposta)
            )
            texto_resposta = limpar_link_pdf(texto_resposta)

            # Renderiza no chat
            st.markdown(texto_resposta)
            if tools_rodadas:
                st.caption(f"🛠️ *Ferramentas utilizadas:* {', '.join([f'`{t}`' for t in tools_rodadas])}")
            if modelos_usados:
                st.caption(f"🤖 *Modelo utilizado:* {', '.join([f'`{model}`' for model in modelos_usados])}")
            if pdf_filename:
                renderizar_download_pdf(pdf_filename)

    # Salva no histórico da sessão do Streamlit
    st.session_state.messages.append({
        "role": "assistant",
        "content": texto_resposta,
        "tools": tools_rodadas,
        "models_used": modelos_usados,
        "pdf_filename": pdf_filename,
    })