import requests
from datetime import datetime
from config import TURSO_DATABASE_URL, TURSO_AUTH_TOKEN


class Database:
    """Conexão com Turso via HTTP API."""

    def __init__(self):
        url = TURSO_DATABASE_URL.replace("libsql://", "https://")
        self.base_url = url
        self.headers = {
            "Authorization": f"Bearer {TURSO_AUTH_TOKEN}",
            "Content-Type": "application/json",
        }
        self._create_table()

    def _execute(self, sql: str, args: list = None) -> dict:
        payload = {
            "requests": [
                {"type": "execute", "stmt": {"sql": sql}},
                {"type": "close"}
            ]
        }
        if args:
            payload["requests"][0]["stmt"]["args"] = [
                self._format_arg(a) for a in args
            ]
        response = requests.post(
            f"{self.base_url}/v2/pipeline",
            json=payload,
            headers=self.headers,
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def _format_arg(self, value):
        if value is None:
            return {"type": "null", "value": None}
        elif isinstance(value, int):
            return {"type": "integer", "value": str(value)}
        elif isinstance(value, float):
            return {"type": "float", "value": value}
        elif isinstance(value, str):
            return {"type": "text", "value": value}
        elif isinstance(value, datetime):
            return {"type": "text", "value": value.isoformat()}
        else:
            return {"type": "text", "value": str(value)}

    def _create_table(self):
        sql = """
            CREATE TABLE IF NOT EXISTS anuncios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                portal TEXT NOT NULL DEFAULT 'olx',
                url TEXT UNIQUE NOT NULL,
                preco REAL,
                area_construida REAL,
                area_terreno REAL,
                quartos INTEGER,
                banheiros INTEGER,
                vagas INTEGER,
                tipo TEXT,
                rua TEXT,
                bairro TEXT,
                cidade TEXT,
                estado TEXT,
                cep TEXT,
                latitude REAL,
                longitude REAL,
                titulo TEXT,
                descricao TEXT,
                fotos_urls TEXT,
                image_count INTEGER,
                preco_condominio REAL,
                iptu REAL,
                preco_por_m2 REAL,
                finalidade TEXT,
                data_publicacao TEXT,
                data_ultima_atualizacao TEXT,
                data_coleta TEXT,
                amenities TEXT,
                anunciante_nome TEXT,
                raw_json TEXT,
                imovel_disponivel TEXT,
                imovel_atualizado TEXT
            )
        """
        self._execute(sql)
        self._execute("CREATE INDEX IF NOT EXISTS idx_cidade ON anuncios(cidade)")
        self._execute("CREATE INDEX IF NOT EXISTS idx_bairro ON anuncios(bairro)")
        self._execute("CREATE INDEX IF NOT EXISTS idx_estado ON anuncios(estado)")
        self._execute("CREATE INDEX IF NOT EXISTS idx_tipo ON anuncios(tipo)")
        print("[DB] Tabela 'anuncios' pronta no Turso (OLX)")

    def save_anuncio(self, data: dict) -> bool:
        try:
            if "data_coleta" not in data:
                data["data_coleta"] = datetime.utcnow().isoformat()
            columns = list(data.keys())
            placeholders = ", ".join(["?" for _ in columns])
            col_names = ", ".join(columns)
            self._execute(
                f"INSERT OR REPLACE INTO anuncios ({col_names}) VALUES ({placeholders})",
                list(data.values()),
            )
            return True
        except Exception as e:
            print(f"Erro ao salvar: {e}")
            return False
