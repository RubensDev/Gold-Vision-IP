import streamlit as st
import pandas as pd
from banco import get_connection
from datetime import date


def listar_servidores():
    with get_connection() as conn:
        cursor = conn.execute("SELECT id, nome FROM servidores ORDER BY nome")
        return cursor.fetchall()


def cadastrar_cliente(nome, telefone, usuario, senha, plano, vencimento, status, valor, servidor_id):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO clientes
                (nome, telefone, usuario_iptv, senha_iptv, plano, vencimento, status, valor_mensalidade, servidor_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (nome, telefone, usuario, senha, plano, str(vencimento), status, valor, servidor_id))
        conn.commit()


def atualizar_cliente(id, nome, telefone, usuario, senha, plano, vencimento, status, valor, servidor_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE clientes SET
                nome              = ?,
                telefone          = ?,
                usuario_iptv      = ?,
                senha_iptv        = ?,
                plano             = ?,
                vencimento        = ?,
                status            = ?,
                valor_mensalidade = ?,
                servidor_id       = ?
            WHERE id = ?
        """, (nome, telefone, usuario, senha, plano, str(vencimento), status, valor, servidor_id, id))
        conn.commit()


def deletar_cliente(cliente_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
        conn.commit()


def buscar_cliente_por_id(cliente_id):
    with get_connection() as conn:
        cursor = conn.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
        return cursor.fetchone()


def listar_clientes(pesquisa=""):
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT
                c.id, c.nome, c.telefone, c.usuario_iptv,
                c.plano, c.vencimento, c.status, c.valor_mensalidade,
                COALESCE(s.nome, 'Sem servidor') AS servidor
            FROM clientes c
            LEFT JOIN servidores s ON c.servidor_id = s.id
            WHERE c.nome LIKE ? OR c.telefone LIKE ?
            ORDER BY c.nome
        """, (f"%{pesquisa}%", f"%{pesquisa}%"))
        return cursor.fetchall()


def buscar_historico(cliente_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT id, valor, data_pag, mes_ref, observacao
            FROM pagamentos
            WHERE cliente_id = ?
            ORDER BY data_pag DESC
        """, (cliente_id,))
        return cursor.fetchall()


def registrar_pagamento_manual(cliente_id, valor, mes_ref, observacao=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO pagamentos (cliente_id, valor, data_pag, mes_ref, observacao)
            VALUES (?, ?, ?, ?, ?)
        """, (cliente_id, valor, str(date.today()), mes_ref, observacao))
        conn.commit()


def deletar_pagamento(pagamento_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM pagamentos WHERE id = ?", (pagamento_id,))
        conn.commit()


def show():
    st.header("👥 Clientes")

    servidores = listar_servidores()
    opcoes_servidor = {s['nome']: s['id'] for s in servidores}
    opcoes_servidor["Sem servidor"] = None
    nomes_servidor = list(opcoes_servidor.keys())

    # ==========================
    # CADASTRO
    # ==========================

    with st.expander("➕ Novo Cliente", expanded=False):
        nome       = st.text_input("Nome", key="novo_nome")
        telefone   = st.text_input("Telefone", key="novo_tel")
        usuario    = st.text_input("Usuário IPTV", key="novo_usuario")
        senha      = st.text_input("Senha IPTV", type="password", key="novo_senha")
        plano      = st.selectbox("Plano", ["Mensal", "Trimestral", "Semestral", "Anual"], key="novo_plano")
        vencimento = st.date_input("Data de vencimento", key="novo_venc")
        status     = st.selectbox("Status", ["Ativo", "Suspenso", "Cancelado"], key="novo_status")
        valor      = st.number_input("Valor da mensalidade (R$)", min_value=0.0, step=0.01, format="%.2f", key="novo_valor")
        servidor_escolhido = st.selectbox("Servidor", nomes_servidor, key="novo_srv")

        if st.button("Salvar Cliente"):
            if not nome or not telefone or not usuario or not senha:
                st.warning("Preencha todos os campos obrigatórios.")
            else:
                cadastrar_cliente(nome, telefone, usuario, senha, plano, vencimento,
                                  status, valor, opcoes_servidor[servidor_escolhido])
                st.success("Cliente cadastrado!")
                st.rerun()

    # ==========================
    # PESQUISA
    # ==========================

    pesquisa = st.text_input("🔍 Pesquisar por nome ou telefone")

    # ==========================
    # EDIÇÃO
    # ==========================

    if "editando_id" in st.session_state and st.session_state.editando_id:
        cliente = buscar_cliente_por_id(st.session_state.editando_id)

        if cliente:
            st.subheader(f"✏️ Editando: {cliente['nome']}")
            with st.container(border=True):
                nome_e     = st.text_input("Nome", value=cliente['nome'], key="edit_nome")
                telefone_e = st.text_input("Telefone", value=cliente['telefone'], key="edit_tel")
                usuario_e  = st.text_input("Usuário IPTV", value=cliente['usuario_iptv'], key="edit_usuario")
                senha_e    = st.text_input("Senha IPTV", value=cliente['senha_iptv'], key="edit_senha")
                plano_e    = st.selectbox("Plano", ["Mensal", "Trimestral", "Semestral", "Anual"],
                                          index=["Mensal", "Trimestral", "Semestral", "Anual"].index(cliente['plano']),
                                          key="edit_plano")
                from datetime import date as dt
                venc_atual   = dt.fromisoformat(cliente['vencimento'])
                vencimento_e = st.date_input("Vencimento", value=venc_atual, key="edit_venc")
                status_e     = st.selectbox("Status", ["Ativo", "Suspenso", "Cancelado"],
                                            index=["Ativo", "Suspenso", "Cancelado"].index(cliente['status']),
                                            key="edit_status")
                valor_e      = st.number_input("Valor (R$)", value=float(cliente['valor_mensalidade']),
                                               min_value=0.0, step=0.01, format="%.2f", key="edit_valor")

                idx_srv = len(nomes_servidor) - 1
                if cliente['servidor_id']:
                    for i, s in enumerate(servidores):
                        if s['id'] == cliente['servidor_id']:
                            idx_srv = i
                            break

                servidor_e = st.selectbox("Servidor", nomes_servidor, index=idx_srv, key="edit_srv")

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("💾 Salvar alterações"):
                        atualizar_cliente(
                            st.session_state.editando_id,
                            nome_e, telefone_e, usuario_e, senha_e,
                            plano_e, vencimento_e, status_e, valor_e,
                            opcoes_servidor[servidor_e]
                        )
                        st.success("Cliente atualizado!")
                        st.session_state.editando_id = None
                        st.rerun()
                with col2:
                    if st.button("❌ Cancelar"):
                        st.session_state.editando_id = None
                        st.rerun()

    # ==========================
    # HISTÓRICO DE PAGAMENTOS
    # ==========================

    if "historico_id" in st.session_state and st.session_state.historico_id:
        cliente = buscar_cliente_por_id(st.session_state.historico_id)

        if cliente:
            st.subheader(f"📋 Histórico de pagamentos — {cliente['nome']}")

            with st.container(border=True):

                # Registrar pagamento manual
                with st.expander("➕ Registrar pagamento"):
                    mes_options = []
                    hoje = date.today()
                    for i in range(6):
                        if hoje.month - i <= 0:
                            mes = date(hoje.year - 1, hoje.month - i + 12, 1)
                        else:
                            mes = date(hoje.year, hoje.month - i, 1)
                        mes_options.append(mes.strftime("%Y-%m"))

                    mes_escolhido = st.selectbox("Mês de referência", mes_options, key="pag_mes")
                    valor_pag     = st.number_input("Valor recebido (R$)",
                                                     value=float(cliente['valor_mensalidade']),
                                                     min_value=0.0, step=0.01, format="%.2f", key="pag_valor")
                    obs_pag       = st.text_input("Observação (opcional)", key="pag_obs")

                    if st.button("✅ Registrar pagamento", key="btn_reg_pag"):
                        registrar_pagamento_manual(
                            st.session_state.historico_id,
                            valor_pag, mes_escolhido, obs_pag
                        )
                        st.success("Pagamento registrado!")
                        st.rerun()

                # Lista de pagamentos
                historico = buscar_historico(st.session_state.historico_id)

                if len(historico) == 0:
                    st.info("Nenhum pagamento registrado ainda.")
                else:
                    total_pago = sum(p['valor'] for p in historico)
                    st.markdown(f"**Total pago:** R$ {total_pago:.2f}  |  **Pagamentos:** {len(historico)}")
                    st.divider()

                    for p in historico:
                        col1, col2, col3, col4 = st.columns([2, 2, 3, 1])
                        with col1:
                            st.markdown(f"📅 **{p['data_pag']}**")
                        with col2:
                            st.markdown(f"💰 R$ {p['valor']:.2f}")
                        with col3:
                            ref = p['mes_ref']
                            st.caption(f"Ref: {ref}  {('— ' + p['observacao']) if p['observacao'] else ''}")
                        with col4:
                            if st.button("🗑️", key=f"del_pag_{p['id']}"):
                                deletar_pagamento(p['id'])
                                st.rerun()

                if st.button("✖️ Fechar histórico"):
                    st.session_state.historico_id = None
                    st.rerun()

    # ==========================
    # LISTA DE CLIENTES
    # ==========================

    st.subheader("📋 Clientes cadastrados")

    clientes = listar_clientes(pesquisa)

    if len(clientes) == 0:
        st.info("Nenhum cliente encontrado.")
    else:
        for c in clientes:
            with st.container(border=True):
                col1, col2, col3 = st.columns([4, 2, 3])

                with col1:
                    st.markdown(f"**{c['nome']}**")
                    st.caption(f"📱 {c['telefone']}  |  🖥️ {c['servidor']}  |  📅 {c['vencimento']}")

                with col2:
                    cor_status = {"Ativo": "🟢", "Suspenso": "🟡", "Cancelado": "🔴"}
                    emoji = cor_status.get(c['status'], "⚪")
                    st.markdown(f"{emoji} **{c['status']}**")
                    st.markdown(f"💰 R$ {c['valor_mensalidade']:.2f}")

                with col3:
                    col_a, col_b, col_c = st.columns(3)
                    with col_a:
                        if st.button("✏️", key=f"edit_{c['id']}", help="Editar"):
                            st.session_state.editando_id  = c['id']
                            st.session_state.historico_id = None
                            st.rerun()
                    with col_b:
                        if st.button("📋", key=f"hist_{c['id']}", help="Histórico"):
                            st.session_state.historico_id = c['id']
                            st.session_state.editando_id  = None
                            st.rerun()
                    with col_c:
                        if st.button("🗑️", key=f"del_{c['id']}", help="Excluir"):
                            deletar_cliente(c['id'])
                            st.rerun()