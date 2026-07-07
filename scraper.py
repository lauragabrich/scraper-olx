import re
import json
import time
import random
import cloudscraper
from bs4 import BeautifulSoup
from tqdm import tqdm
from config import USER_AGENTS, ESTADOS_URL, REQUEST_DELAY_MIN, REQUEST_DELAY_MAX
from database import Database


class OLXScraper:
    """Scraper OLX - coleta via listagem + JSON-LD individual."""

    def __init__(self):
        self.db = Database()
        self.scraper = cloudscraper.create_scraper(
            browser={"browser": "chrome", "platform": "windows", "mobile": False}
        )

    def _wait(self):
        time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))

    def _get_headers(self):
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "pt-BR,pt;q=0.9",
        }

    def get_listing_links(self, estado: str, page: int) -> list[str]:
        """Pega links de anúncios de uma página de listagem."""
        estado_slug = ESTADOS_URL.get(estado.upper(), f"estado-{estado.lower()}")
        if page == 1:
            url = f"https://www.olx.com.br/imoveis/venda/{estado_slug}"
        else:
            url = f"https://www.olx.com.br/imoveis/venda/{estado_slug}?o={page}"

        self._wait()
        try:
            r = self.scraper.get(url, headers=self._get_headers(), timeout=20)
            if r.status_code != 200:
                return []
        except Exception:
            return []

        links = re.findall(
            r'href="(https://[^"]*olx\.com\.br/[^"]*imoveis[^"]*\d+)"',
            r.text
        )
        links = list(set(links))
        # Remove links da listagem
        links = [l for l in links if "/venda/" not in l.split("imoveis/")[-1]]
        return links

    def scrape_individual(self, url: str) -> dict | None:
        """Scrape de um anúncio individual via JSON-LD."""
        self._wait()
        try:
            r = self.scraper.get(url, headers=self._get_headers(), timeout=20)
            if r.status_code != 200:
                return None
        except Exception:
            return None

        html = r.text
        soup = BeautifulSoup(html, "html.parser")

        # Extrai JSON-LD
        json_ld = None
        for script in soup.find_all("script", {"type": "application/ld+json"}):
            try:
                json_ld = json.loads(script.string)
                break
            except (json.JSONDecodeError, TypeError):
                continue

        if not json_ld:
            return None

        return self._parse(json_ld, html, url)

    def _parse(self, data: dict, html: str, url: str) -> dict | None:
        """Parse JSON-LD + HTML do OLX."""
        try:
            obj = data.get("Object", {})
            location = data.get("location", {}).get("address", {})
            price_spec = data.get("priceSpecification", {})

            # Preço
            preco = price_spec.get("price") or data.get("offers", {}).get("price")
            preco_val = float(preco) if preco else None

            # Fotos
            images = obj.get("image", [])
            fotos = "|".join([img.get("contentUrl", "") for img in images if img.get("contentUrl")])
            image_count = len(images)

            # Descrição
            descricao = obj.get("description", "")
            descricao = re.sub(r'<br\s*/?>', '\n', descricao)
            descricao = re.sub(r'<[^>]+>', '', descricao).strip()

            # Detalhes do HTML
            area = self._extract_number(r'(\d+)\s*m²', html)
            quartos = self._extract_number(r'(\d+)\s*[Qq]uarto', html)
            banheiros = self._extract_number(r'(\d+)\s*[Bb]anheiro', html)
            vagas = self._extract_number(r'(\d+)\s*[Vv]aga', html)

            # Condomínio e IPTU
            condo = self._extract_price(r'[Cc]ondomínio.*?R\$\s*([\d.,]+)', html)
            iptu = self._extract_price(r'IPTU.*?R\$\s*([\d.,]+)', html)

            # Bairro do título
            bairro = self._extract_bairro(html)

            # Tipo
            tipo = self._detect_tipo(obj.get("name", ""), url)

            # Preço por m²
            preco_por_m2 = round(preco_val / area, 2) if preco_val and area and area > 0 else None

            # Raw JSON
            raw_json = json.dumps(data, ensure_ascii=False)

            return {
                "portal": "olx",
                "url": url,
                "titulo": obj.get("name"),
                "descricao": descricao or None,
                "preco": preco_val,
                "preco_condominio": condo,
                "iptu": iptu,
                "preco_por_m2": preco_por_m2,
                "tipo": tipo,
                "area_construida": area,
                "quartos": quartos,
                "banheiros": banheiros,
                "vagas": vagas,
                "bairro": bairro,
                "cidade": location.get("addressLocality"),
                "estado": location.get("addressRegion"),
                "cep": location.get("postalCode"),
                "fotos_urls": fotos or None,
                "image_count": image_count,
                "finalidade": "venda",
                "raw_json": raw_json,
            }
        except Exception:
            return None

    def _extract_number(self, pattern: str, html: str) -> int | None:
        match = re.search(pattern, html)
        return int(match.group(1)) if match else None

    def _extract_price(self, pattern: str, html: str) -> float | None:
        match = re.search(pattern, html[:50000])
        if match:
            val = match.group(1).replace(".", "").replace(",", ".")
            try:
                return float(val)
            except ValueError:
                return None
        return None

    def _extract_bairro(self, html: str) -> str | None:
        match = re.search(r'<title>.*?-\s*([^,]+),\s*\w', html)
        return match.group(1).strip() if match else None

    def _detect_tipo(self, name: str, url: str) -> str | None:
        text = (name + " " + url).lower()
        if "apartamento" in text: return "apartamento"
        elif "casa" in text or "sobrado" in text: return "casa"
        elif "terreno" in text or "lote" in text: return "terreno"
        elif "kitnet" in text or "studio" in text: return "kitnet"
        elif "cobertura" in text: return "cobertura"
        elif "comercial" in text or "sala" in text or "loja" in text: return "comercial"
        return None

    def run(self, estado: str, start_page: int = 1, max_pages: int = 100, limit: int = None):
        """Roda scraping de um estado."""
        print(f"\n{'='*50}")
        print(f"OLX Scraper - Estado: {estado}")
        print(f"{'='*50}\n")

        saved = 0
        consecutive_empty = 0

        for page in tqdm(range(start_page, start_page + max_pages), desc=f"[OLX-{estado}]"):
            links = self.get_listing_links(estado, page)

            if not links:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    print(f"\n[OLX] 3 páginas vazias, parando.")
                    break
                continue

            consecutive_empty = 0

            for link in links:
                data = self.scrape_individual(link)
                if data and self.db.save_anuncio(data):
                    saved += 1

                if limit and saved >= limit:
                    print(f"\n[OLX] Limite de {limit} atingido.")
                    return saved, page + 1

        print(f"\n[OLX-{estado}] Total: {saved} anúncios salvos")
        return saved, -1
