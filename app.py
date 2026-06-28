import streamlit as st
from banco import inicializar_banco

inicializar_banco()

st.set_page_config(
    page_title="Gold Vision IP",
    page_icon="📺",
    layout="wide"
)

st.sidebar.title("📋 Menu")

pagina = st.sidebar.radio(
    "Escolha uma opção",
    [
        "🏠 Dashboard",
        "👥 Clientes",
        "💰 Financeiro",
        "📅 Vencimentos",
        "⚙️ Configurações"
    ]
)

if pagina == "🏠 Dashboard":
    import dashboard
    dashboard.show()

elif pagina == "👥 Clientes":
    import clientes
    clientes.show()

elif pagina == "💰 Financeiro":
    import financeiro
    financeiro.show()

elif pagina == "📅 Vencimentos":
    import vencimentos
    vencimentos.show()

elif pagina == "⚙️ Configurações":
    import configuracoes
    configuracoes.show()