import os
from dotenv import load_dotenv

load_dotenv()

AZURE_SQL_SERVER = os.getenv("AZURE_SQL_SERVER", "servidorimoveis.database.windows.net")
AZURE_SQL_DATABASE = os.getenv("AZURE_SQL_DATABASE", "imoveis")
AZURE_SQL_USER = os.getenv("AZURE_SQL_USER", "adimoveis")
AZURE_SQL_PASSWORD = os.getenv("AZURE_SQL_PASSWORD", "")
REQUEST_DELAY_MIN = float(os.getenv("REQUEST_DELAY_MIN", "2.0"))
REQUEST_DELAY_MAX = float(os.getenv("REQUEST_DELAY_MAX", "4.0"))

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

ESTADOS_URL = {
    "SP": "estado-sp", "RJ": "estado-rj", "MG": "estado-mg",
    "PR": "estado-pr", "RS": "estado-rs", "SC": "estado-sc",
    "BA": "estado-ba", "PE": "estado-pe", "CE": "estado-ce",
    "DF": "estado-df", "GO": "estado-go", "PA": "estado-pa",
    "AM": "estado-am", "MA": "estado-ma", "ES": "estado-es",
    "MT": "estado-mt", "MS": "estado-ms", "PB": "estado-pb",
    "RN": "estado-rn", "AL": "estado-al", "PI": "estado-pi",
    "SE": "estado-se", "TO": "estado-to", "RO": "estado-ro",
    "AC": "estado-ac", "AP": "estado-ap", "RR": "estado-rr",
}
