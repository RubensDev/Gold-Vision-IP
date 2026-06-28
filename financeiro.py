import streamlit as st
from banco import get_connection
from datetime import date


def listar_servidores():
    with get_connection() as conn:
        cursor = conn.execute("SELECT * FROM servidores ORDER BY nome")
        return cursor.fetchall()


def cadastrar_servidor(nome, link, usuario, senha, custo_mensal, creditos_totais, custo_por_cliente, observacoes):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO servidores (nome, link, usuario, senha, custo_mensal, creditos_totais, custo_por_cliente, observacoes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (nome, link, usuario, senha, custo_mensal, creditos_totais, custo_por_cliente, observacoes))
        conn.commit()


def atualizar_servidor(id, nome, link, usuario, senha, custo_mensal, creditos_totais, custo_por_cliente, observacoes):
    with get_connection() as conn:
        conn.execute("""
            UPDATE servidores SET
                nome              = ?,
                link              = ?,
                usuario           = ?,
                senha             = ?,
                custo_mensal      = ?,
                creditos_totais   = ?,
                custo_por_cliente = ?,
                observacoes       = ?
            WHERE id = ?
        """, (nome, link, usuario, senha, custo_mensal, creditos_totais, custo_por_cliente, observacoes, id))
        conn.commit()


def deletar_servidor(servidor_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM servidores WHERE id = ?", (servidor_id,))
        conn.commit()


def creditos_usados(servidor_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes
            WHERE servidor_id = ? AND status = 'Ativo'
        """, (servidor_id,))
        return cursor.fetchone()[0]


def registrar_pagamento(cliente_id, valor, mes_ref, observacao=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO pagamentos (cliente_id, valor, data_pag, mes_ref, observacao)
            VALUES (?, ?, ?, ?, ?)
        """, (cliente_id, valor, str(date.today()), mes_ref, observacao))
        conn.commit()


def calcular_resumo_financeiro():
    with get_connection() as conn:
        mes_atual = date.today().strftime("%Y-%m")

        # Total recebido esse mês via pagamentos registrados
        cursor = conn.execute("""
            SELECT COALESCE(SUM(valor), 0) FROM pagamentos
            WHERE mes_ref = ?
        """, (mes_atual,))
        recebido_mes = cursor.fetchone()[0]

        # Total investido em servidores
        cursor = conn.execute("""
            SELECT COALESCE(SUM(custo_mensal), 0) FROM servidores
        """)
        total_investido = cursor.fetchone()[0]

        # Receita esperada (todos ativos)
        cursor = conn.execute("""
            SELECT COALESCE(SUM(valor_mensalidade), 0)
            FROM clientes WHERE status = 'Ativo'
        """)
        receita_esperada = cursor.fetchone()[0]

        # Lucro real usando custo_por_cliente de cada servidor
        cursor = conn.execute("""
            SELECT COALESCE(SUM(c.valor_mensalidade - COALESCE(s.custo_por_cliente, 0)), 0)
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.status = 'Ativo'
        """)
        lucro_esperado = cursor.fetchone()[0]

        # Contagem de pagamentos
        cursor = conn.execute("""
            SELECT COUNT(*) FROM clientes WHERE status = 'Ativo'
        """)
        total_ativos = cursor.fetchone()[0]

        cursor = conn.execute("""
            SELECT COUNT(DISTINCT cliente_id) FROM pagamentos WHERE mes_ref = ?
        """, (mes_atual,))
        ja_pagaram = cursor.fetchone()[0]

        return {
            "recebido_mes":     recebido_mes,
            "total_investido":  total_investido,
            "receita_esperada": receita_esperada,
            "lucro_esperado":   lucro_esperado,
            "lucro_real":       recebido_mes - total_investido,
            "total_ativos":     total_ativos,
            "ja_pagaram":       ja_pagaram,
            "pendentes":        total_ativos - ja_pagaram
        }


def calcular_lucro_por_servidor():
    servidores = listar_servidores()
    resultado = []

    for s in servidores:
        usados = creditos_usados(s['id'])

        with get_connection() as conn:
            cursor = conn.execute("""
                SELECT COALESCE(SUM(valor_mensalidade), 0)
                FROM clientes
                WHERE servidor_id = ? AND status = 'Ativo'
            """, (s['id'],))
            receita_clientes = cursor.fetchone()[0]

        # Custo real = custo_por_cliente × clientes ativos nesse servidor
        custo_real  = s['custo_por_cliente'] * usados
        lucro       = receita_clientes - custo_real
        percentual  = (usados / s['creditos_totais'] * 100) if s['creditos_totais'] > 0 else 0

        resultado.append({
            "id":               s['id'],
            "nome":             s['nome'],
            "link":             s['link'],
            "usuario":          s['usuario'],
            "senha":            s['senha'],
            "observacoes":      s['observacoes'],
            "custo_mensal":     s['custo_mensal'],
            "creditos_totais":  s['creditos_totais'],
            "custo_por_cliente": s['custo_por_cliente'],
            "usados":           usados,
            "disponiveis":      s['creditos_totais'] - usados,
            "receita":          receita_clientes,
            "custo_real":       custo_real,
            "lucro":            lucro,
            "percentual":       percentual
        })

    return resultado


def clientes_pendentes_mes():
    mes_atual = date.today().strftime("%Y-%m")
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT c.id, c.nome, c.telefone, c.valor_mensalidade, c.vencimento
            FROM clientes c
            WHERE c.status = 'Ativo'
            AND c.id NOT IN (
                SELECT cliente_id FROM pagamentos WHERE mes_ref = ?
            )
            ORDER BY c.vencimento
        """, (mes_atual,))
        return cursor.fetchall()


def show():
    st.header("💰 Financeiro")

    resumo   = calcular_resumo_financeiro()
    mes_atual = date.today().strftime("%Y-%m")

    # ==========================
    # RESUMO DO MÊS
    # ==========================

    st.subheader("📊 Resumo do mês")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📥 Recebido", f"R$ {resumo['recebido_mes']:.2f}")
    with col2:
        st.metric("📤 Investido", f"R$ {resumo['total_investido']:.2f}")
    with col3:
        st.metric("💵 Lucro real", f"R$ {resumo['lucro_real']:.2f}")
    with col4:
        st.metric("⏳ Esperado", f"R$ {resumo['receita_esperada']:.2f}")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("✅ Já pagaram", resumo['ja_pagaram'])
    with col2:
        st.metric("⚠️ Pendentes", resumo['pendentes'])
    with col3:
        st.metric("👥 Ativos", resumo['total_ativos'])
    with col4:
        st.metric("📈 Lucro esperado", f"R$ {resumo['lucro_esperado']:.2f}")

    st.divider()

    # ==========================
    # PENDENTES DO MÊS
    # ==========================

    st.subheader("⚠️ Pagamentos pendentes este mês")

    pendentes = clientes_pendentes_mes()

    if len(pendentes) == 0:
        st.success("✅ Todos os clientes pagaram esse mês!")
    else:
        for p in pendentes:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 2])

                with col1:
                    st.markdown(f"**{p['nome']}**")
                    st.caption(f"📅 Vence: {p['vencimento']}")

                with col2:
                    st.markdown(f"Valor: **R$ {p['valor_mensalidade']:.2f}**")
                    numero = p['telefone'].replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
                    if not numero.startswith("55"):
                        numero = "55" + numero
                    msg = f"Olá {p['nome']}, tudo bem? Passando para lembrar que sua mensalidade de R$ {p['valor_mensalidade']:.2f} está pendente. Qualquer dúvida estou à disposição!"
                    link_whats = f"https://wa.me/{numero}?text={msg.replace(' ', '%20')}"
                    st.link_button("📲 WhatsApp", link_whats)

                with col3:
                    if st.button("✅ Registrar pagamento", key=f"pag_{p['id']}"):
                        registrar_pagamento(p['id'], p['valor_mensalidade'], mes_atual)
                        st.success(f"{p['nome']} marcado como pago!")
                        st.rerun()

    st.divider()

    # ==========================
    # ANÁLISE POR SERVIDOR
    # ==========================

    st.subheader("🖥️ Análise por servidor")

    servidores_calc = calcular_lucro_por_servidor()

    for s in servidores_calc:
        with st.container(border=True):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(f"### 🖥️ {s['nome']}")
            with col2:
                if st.button("✏️ Editar", key=f"edit_srv_{s['id']}"):
                    st.session_state.editando_servidor_id = s['id']
                    st.rerun()
                if st.button("🗑️ Excluir", key=f"del_srv_{s['id']}"):
                    deletar_servidor(s['id'])
                    st.rerun()

            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("🎫 Créditos", s['creditos_totais'])
            with col2:
                st.metric("✅ Em uso", s['usados'])
            with col3:
                st.metric("🟢 Livres", s['disponiveis'])
            with col4:
                st.metric("💸 Custo/cliente", f"R$ {s['custo_por_cliente']:.2f}")
            with col5:
                st.metric("💵 Lucro", f"R$ {s['lucro']:.2f}")

            st.progress(
                int(min(s['percentual'], 100)),
                text=f"Ocupação: {s['percentual']:.0f}% — Receita: R$ {s['receita']:.2f} | Custo real: R$ {s['custo_real']:.2f}"
            )

            with st.expander("🔐 Ver acesso ao painel"):
                st.code(f"Usuário: {s['usuario']}")
                st.code(f"Senha:   {s['senha']}")
                st.caption(f"🔗 {s['link']}")
                if s['observacoes']:
                    st.info(f"📝 {s['observacoes']}")

    st.divider()

    # ==========================
    # ADICIONAR SERVIDOR
    # ==========================

    with st.expander("➕ Adicionar Servidor"):
        nome             = st.text_input("Nome do servidor")
        link             = st.text_input("Link do servidor")
        usuario_srv      = st.text_input("Seu usuário no painel")
        senha_srv        = st.text_input("Sua senha no painel", type="password")
        custo            = st.number_input("Custo mensal total (R$)", min_value=0.0, step=0.01, format="%.2f")
        creditos         = st.number_input("Créditos comprados", min_value=0, step=1)
        custo_por_cli    = st.number_input("Custo por cliente (R$)", min_value=0.0, step=0.01, format="%.2f",
                                            help="Quanto cada cliente custa nesse servidor. Ex: R$ 5 se 1 crédito de R$10 serve 2 clientes.")
        obs              = st.text_area("Observações (opcional)")

        if st.button("Salvar Servidor"):
            if not nome or not link:
                st.warning("Preencha pelo menos nome e link.")
            else:
                cadastrar_servidor(nome, link, usuario_srv, senha_srv, custo, creditos, custo_por_cli, obs)
                st.success("Servidor cadastrado!")
                st.rerun()

    # ==========================
    # EDIÇÃO DE SERVIDOR
    # ==========================

    if "editando_servidor_id" in st.session_state and st.session_state.editando_servidor_id:
        srv_id = st.session_state.editando_servidor_id

        with get_connection() as conn:
            srv = conn.execute("SELECT * FROM servidores WHERE id = ?", (srv_id,)).fetchone()

        if srv:
            st.divider()
            st.subheader(f"✏️ Editando: {srv['nome']}")

            with st.container(border=True):
                nome_e      = st.text_input("Nome", value=srv['nome'], key="esrv_nome")
                link_e      = st.text_input("Link", value=srv['link'], key="esrv_link")
                usuario_e   = st.text_input("Usuário", value=srv['usuario'], key="esrv_user")
                senha_e     = st.text_input("Senha", value=srv['senha'], key="esrv_senha")
                custo_e     = st.number_input("Custo mensal (R$)", value=float(srv['custo_mensal']),
                                               min_value=0.0, step=0.01, format="%.2f", key="esrv_custo")
                creditos_e  = st.number_input("Créditos", value=int(srv['creditos_totais']),
                                               min_value=0, step=1, key="esrv_cred")
                custo_cli_e = st.number_input("Custo por cliente (R$)", value=float(srv['custo_por_cliente']),
                                               min_value=0.0, step=0.01, format="%.2f", key="esrv_cpc")
                obs_e       = st.text_area("Observações", value=srv['observacoes'] or "", key="esrv_obs")

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("💾 Salvar"):
                        atualizar_servidor(srv_id, nome_e, link_e, usuario_e, senha_e,
                                           custo_e, creditos_e, custo_cli_e, obs_e)
                        st.success("Atualizado!")
                        st.session_state.editando_servidor_id = None
                        st.rerun()
                with col2:
                    if st.button("❌ Cancelar", key="cancel_srv"):
                        st.session_state.editando_servidor_id = None
                        st.rerun()