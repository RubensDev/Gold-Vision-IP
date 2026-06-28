import sqlite3
import os

CAMINHO_BANCO = os.path.join(os.path.dirname(__file__), "iptv.db")


def get_connection():
    conn = sqlite3.connect(CAMINHO_BANCO)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_banco():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS servidores (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                nome             TEXT NOT NULL,
                link             TEXT NOT NULL,
                usuario          TEXT NOT NULL DEFAULT '',
                senha            TEXT NOT NULL DEFAULT '',
                custo_mensal     REAL NOT NULL DEFAULT 0,
                creditos_totais  INTEGER NOT NULL DEFAULT 0,
                custo_por_cliente REAL NOT NULL DEFAULT 0,
                observacoes      TEXT DEFAULT ''
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                nome              TEXT NOT NULL,
                telefone          TEXT NOT NULL,
                usuario_iptv      TEXT NOT NULL,
                senha_iptv        TEXT NOT NULL,
                plano             TEXT NOT NULL,
                vencimento        TEXT NOT NULL,
                status            TEXT NOT NULL,
                valor_mensalidade REAL NOT NULL DEFAULT 0,
                servidor_id       INTEGER,
                FOREIGN KEY (servidor_id) REFERENCES servidores(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS pagamentos (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id  INTEGER NOT NULL,
                valor       REAL NOT NULL,
                data_pag    TEXT NOT NULL,
                mes_ref     TEXT NOT NULL,
                observacao  TEXT DEFAULT '',
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            )
        """)

        conn.commit()