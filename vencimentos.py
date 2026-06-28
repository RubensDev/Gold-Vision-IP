import streamlit as st
from banco import get_connection
from datetime import date, timedelta


def buscar_vencimentos():
    hoje     = date.today()
    amanha   = hoje + timedelta(days=1)
    em3dias  = hoje + timedelta(days=3)
    em7dias  = hoje + timedelta(days=7)

    with get_connection() as conn:

        # Atrasados
        atrasados = conn.execute("""
            SELECT c.id, c.nome, c.telefone, c.vencimento, c.valor_mensalidade,
                   COALESCE(s.nome, 'Sem servidor') AS servidor
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.status = 'Ativo' AND c.vencimento < ?
            ORDER BY c.vencimento
        """, (str(hoje),)).fetchall()

        # Vencem hoje
        vencem_hoje = conn.execute("""
            SELECT c.id, c.nome, c.telefone, c.vencimento, c.valor_mensalidade,
                   COALESCE(s.nome, 'Sem servidor') AS servidor
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.status = 'Ativo' AND c.vencimento = ?
            ORDER BY c.nome
        """, (str(hoje),)).fetchall()

        # Vencem amanhã
        vencem_amanha = conn.execute("""
            SELECT c.id, c.nome, c.telefone, c.vencimento, c.valor_mensalidade,
                   COALESCE(s.nome, 'Sem servidor') AS servidor
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.status = 'Ativo' AND c.vencimento = ?
            ORDER BY c.nome
        """, (str(amanha),)).fetchall()

        # Vencem nos próximos 7 dias
        proximos = conn.execute("""
            SELECT c.id, c.nome, c.telefone, c.vencimento, c.valor_mensalidade,
                   COALESCE(s.nome, 'Sem servidor') AS servidor
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.status = 'Ativo' AND c.vencimento > ? AND c.vencimento <= ?
            ORDER BY c.vencimento
        """, (str(amanha), str(em7dias),)).fetchall()

    return atrasados, vencem_hoje, vencem_amanha, proximos


def montar_link_whatsapp(telefone, nome, vencimento, valor, tipo):
    numero = telefone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if not numero.startswith("55"):
        numero = "55" + numero

    if tipo == "atrasado":
        msg = f"Olá {nome}! Seu acesso IPTV venceu em {vencimento} e está em atraso. O valor é R$ {valor:.2f}. Entre em contato para regularizar!"
    elif tipo == "hoje":
        msg = f"Olá {nome}! Seu acesso IPTV vence HOJE ({vencimento}). O valor é R$ {valor:.2f}. Qualquer dúvida estou à disposição!"
    else:
        msg = f"Olá {nome}! Seu acesso IPTV vence em {vencimento}. O valor é R$ {valor:.2f}. Qualquer dúvida estou à disposição!"

    return f"https://wa.me/{numero}?text={msg.replace(' ', '%20')}"


def card_cliente(c, tipo):
    with st.container(border=True):
        col1, col2, col3 = st.columns([3, 2, 2])

        with col1:
            st.markdown(f"**{c['nome']}**")
            st.caption(f"📱 {c['telefone']}  |  🖥️ {c['servidor']}")

        with col2:
            st.markdown(f"📅 Vence: **{c['vencimento']}**")
            st.markdown(f"💰 Valor: **R$ {c['valor_mensalidade']:.2f}**")

        with col3:
            link = montar_link_whatsapp(
                c['telefone'], c['nome'],
                c['vencimento'], c['valor_mensalidade'], tipo
            )
            st.link_button("📲 WhatsApp", link)


def show():
    st.header("📅 Vencimentos")

    atrasados, vencem_hoje, vencem_amanha, proximos = buscar_vencimentos()

    # ==========================
    # RESUMO RÁPIDO
    # ==========================

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🔴 Atrasados",     len(atrasados))
    with col2:
        st.metric("🟡 Vencem hoje",   len(vencem_hoje))
    with col3:
        st.metric("🟠 Vencem amanhã", len(vencem_amanha))
    with col4:
        st.metric("🔵 Próximos 7d",   len(proximos))

    st.divider()

    # ==========================
    # ATRASADOS
    # ==========================

    st.subheader(f"🔴 Atrasados ({len(atrasados)})")

    if len(atrasados) == 0:
        st.success("Nenhum cliente atrasado!")
    else:
        for c in atrasados:
            card_cliente(c, "atrasado")

    st.divider()

    # ==========================
    # VENCEM HOJE
    # ==========================

    st.subheader(f"🟡 Vencem hoje ({len(vencem_hoje)})")

    if len(vencem_hoje) == 0:
        st.info("Nenhum cliente vence hoje.")
    else:
        for c in vencem_hoje:
            card_cliente(c, "hoje")

    st.divider()

    # ==========================
    # VENCEM AMANHÃ
    # ==========================

    st.subheader(f"🟠 Vencem amanhã ({len(vencem_amanha)})")

    if len(vencem_amanha) == 0:
        st.info("Nenhum cliente vence amanhã.")
    else:
        for c in vencem_amanha:
            card_cliente(c, "amanha")

    st.divider()

    # ==========================
    # PRÓXIMOS 7 DIAS
    # ==========================

    st.subheader(f"🔵 Próximos 7 dias ({len(proximos)})")

    if len(proximos) == 0:
        st.info("Nenhum vencimento nos próximos 7 dias.")
    else:
        for c in proximos:
            card_cliente(c, "proximo")