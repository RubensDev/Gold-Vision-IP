import streamlit as st
from banco import get_connection
from datetime import date, timedelta


def buscar_dados_dashboard():
    hoje      = date.today()
    em7dias   = hoje + timedelta(days=7)
    mes_atual = hoje.strftime("%Y-%m")

    with get_connection() as conn:

        cursor = conn.execute("""
            SELECT status, COUNT(*) as total
            FROM clientes
            GROUP BY status
        """)
        status_counts = {row['status']: row['total'] for row in cursor.fetchall()}

        cursor = conn.execute("""
            SELECT COALESCE(SUM(valor_mensalidade), 0)
            FROM clientes WHERE status = 'Ativo'
        """)
        receita_esperada = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COALESCE(SUM(valor), 0)
            FROM pagamentos WHERE mes_ref = ?
        """, (mes_atual,))
        recebido_mes = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COALESCE(SUM(custo_mensal), 0) FROM servidores
        """)
        total_investido = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COALESCE(SUM(c.valor_mensalidade - COALESCE(s.custo_por_cliente, 0)), 0)
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.status = 'Ativo'
        """)
        lucro_esperado = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes
            WHERE status = 'Ativo' AND vencimento < ?
        """, (str(hoje),))
        atrasados = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes
            WHERE status = 'Ativo' AND vencimento = ?
        """, (str(hoje),))
        vencem_hoje = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes
            WHERE status = 'Ativo' AND vencimento > ? AND vencimento <= ?
        """, (str(hoje), str(em7dias)))
        vencem_em_breve = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes
            WHERE status = 'Ativo'
            AND id NOT IN (
                SELECT cliente_id FROM pagamentos WHERE mes_ref = ?
            )
        """, (mes_atual,))
        pendentes = cursor.fetchone()[0]

        cursor = conn.execute("SELECT COUNT(*) FROM servidores")
        total_servidores = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COALESCE(SUM(creditos_totais), 0) FROM servidores
        """)
        creditos_totais = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes WHERE status = 'Ativo'
        """)
        creditos_em_uso = cursor.fetchone()[0]

        # Servidores com poucos créditos disponíveis
        cursor = conn.execute("""
            SELECT
                s.nome,
                s.creditos_totais,
                COUNT(c.id) AS em_uso,
                (s.creditos_totais - COUNT(c.id)) AS disponiveis
            FROM servidores s
            LEFT JOIN clientes c ON c.servidor_id = s.id AND c.status = 'Ativo'
            GROUP BY s.id
            HAVING disponiveis <= 2
            ORDER BY disponiveis ASC
        """)
        servidores_criticos = cursor.fetchall()

    return {
        "ativos":              status_counts.get("Ativo", 0),
        "suspensos":           status_counts.get("Suspenso", 0),
        "cancelados":          status_counts.get("Cancelado", 0),
        "receita_esperada":    receita_esperada,
        "recebido_mes":        recebido_mes,
        "total_investido":     total_investido,
        "lucro_esperado":      lucro_esperado,
        "lucro_real":          recebido_mes - total_investido,
        "atrasados":           atrasados,
        "vencem_hoje":         vencem_hoje,
        "vencem_em_breve":     vencem_em_breve,
        "pendentes":           pendentes,
        "total_servidores":    total_servidores,
        "creditos_totais":     creditos_totais,
        "creditos_em_uso":     creditos_em_uso,
        "creditos_livres":     creditos_totais - creditos_em_uso,
        "servidores_criticos": servidores_criticos
    }


def show():
    hoje = date.today()
    st.title("📺 Gold Vision IP")
    st.caption(f"Hoje é {hoje.strftime('%d/%m/%Y')}  |  Painel atualizado em tempo real")

    d = buscar_dados_dashboard()

    # ==========================
    # ALERTAS CRÍTICOS NO TOPO
    # ==========================

    if d['servidores_criticos']:
        for srv in d['servidores_criticos']:
            disponiveis = srv['disponiveis']
            if disponiveis <= 0:
                st.error(
                    f"🚨 **{srv['nome']}** — Créditos ESGOTADOS! "
                    f"({srv['em_uso']}/{srv['creditos_totais']} em uso). "
                    f"Compre mais créditos para ativar novos clientes."
                )
            elif disponiveis == 1:
                st.warning(
                    f"⚠️ **{srv['nome']}** — Último crédito disponível! "
                    f"({srv['em_uso']}/{srv['creditos_totais']} em uso). "
                    f"Considere comprar mais em breve."
                )
            else:
                st.warning(
                    f"⚠️ **{srv['nome']}** — Apenas {disponiveis} crédito(s) disponível(is). "
                    f"({srv['em_uso']}/{srv['creditos_totais']} em uso). "
                    f"Fique de olho!"
                )

    # ==========================
    # CLIENTES
    # ==========================

    st.subheader("👥 Clientes")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("✅ Ativos",     d['ativos'])
    with col2:
        st.metric("⏸️ Suspensos",  d['suspensos'])
    with col3:
        st.metric("❌ Cancelados", d['cancelados'])
    with col4:
        total = d['ativos'] + d['suspensos'] + d['cancelados']
        st.metric("👥 Total",      total)

    st.divider()

    # ==========================
    # FINANCEIRO
    # ==========================

    st.subheader("💰 Financeiro do mês")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📥 Recebido",      f"R$ {d['recebido_mes']:.2f}")
    with col2:
        st.metric("⏳ Esperado",       f"R$ {d['receita_esperada']:.2f}")
    with col3:
        st.metric("📤 Investido",      f"R$ {d['total_investido']:.2f}")
    with col4:
        st.metric("💵 Lucro esperado", f"R$ {d['lucro_esperado']:.2f}")

    if d['receita_esperada'] > 0:
        percentual_recebido = (d['recebido_mes'] / d['receita_esperada']) * 100
        st.progress(
            int(min(percentual_recebido, 100)),
            text=f"Recebido: {percentual_recebido:.0f}% da receita esperada  |  ⚠️ {d['pendentes']} cliente(s) pendente(s)"
        )

    st.divider()

    # ==========================
    # ALERTAS DE VENCIMENTO
    # ==========================

    st.subheader("📅 Alertas de vencimento")

    col1, col2, col3 = st.columns(3)
    with col1:
        if d['atrasados'] > 0:
            st.error(f"🔴 {d['atrasados']} cliente(s) em atraso")
        else:
            st.success("🔴 Nenhum atrasado")
    with col2:
        if d['vencem_hoje'] > 0:
            st.warning(f"🟡 {d['vencem_hoje']} vence(m) hoje")
        else:
            st.success("🟡 Nenhum vence hoje")
    with col3:
        if d['vencem_em_breve'] > 0:
            st.info(f"🔵 {d['vencem_em_breve']} vence(m) em até 7 dias")
        else:
            st.success("🔵 Nenhum vence em breve")

    st.divider()

    # ==========================
    # SERVIDORES
    # ==========================

    st.subheader("🖥️ Servidores")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🖥️ Servidores",     d['total_servidores'])
    with col2:
        st.metric("🎫 Créditos totais", d['creditos_totais'])
    with col3:
        st.metric("✅ Em uso",          d['creditos_em_uso'])
    with col4:
        st.metric("🟢 Disponíveis",     d['creditos_livres'])

    if d['creditos_totais'] > 0:
        percent_uso = (d['creditos_em_uso'] / d['creditos_totais']) * 100
        st.progress(
            int(min(percent_uso, 100)),
            text=f"Ocupação geral dos servidores: {percent_uso:.0f}%"
        )