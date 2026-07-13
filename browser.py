"""Gerencia Selenium com undetected-chromedriver."""
import time
import random
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def create_driver(headless: bool = False) -> uc.Chrome:
    """Cria driver Chrome não-detectável (visível para bypass Cloudflare)."""
    options = uc.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--lang=pt-BR")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = uc.Chrome(options=options)
    return driver


def fetch_page(driver: uc.Chrome, url: str, wait_time: int = 10) -> str:
    """Acessa URL e retorna HTML renderizado."""
    driver.get(url)
    time.sleep(random.uniform(2.0, 4.0))

    # Espera body carregar
    try:
        WebDriverWait(driver, wait_time).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
    except Exception:
        pass

    return driver.page_source


def is_expired(html: str) -> bool:
    """Verifica se o anúncio expirou."""
    indicators = [
        "anúncio não está mais disponível",
        "esse anúncio já foi removido",
        "anúncio expirado",
        "this ad is no longer available",
    ]
    html_lower = html.lower()
    return any(ind in html_lower for ind in indicators)
