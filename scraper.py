"""
Scraper OLX Brasil — Sitemap (regiões) + cloudscraper (busca) + Selenium (anúncios).

Fase 1a: sitemap → regiões
Fase 1b: cloudscraper → pagina regiões → links de anúncios
Fase 2:  Selenium → visita anúncio → extrai initial-data / JSON-LD
"""

import gzip
import html as html_module
import json
import re
import time
import random
import logging
from xml.etree import ElementTree
from datetime import datetime, timezone
from bs4 import BeautifulSoup
import cloudscraper
from browser import create_driver, fetch_page, is_expired
from database import Database

logger = logging.getLogger(__name__)


class OLXScraper:
    """Scraper OLX via sitemap + Selenium."""

    ALL_UFS = [
        "ac", "al", "am", "ap", "ba", "ce", "df", "es", "go", "ma",
        "mg", "ms", "mt", "pa", "pb", "pe", "pi", "pr", "rj", "rn",
        "ro", "rr", "rs", "sc", "se", "sp", "to",
    ]

    def __init__(self):
        self.db = Database()
        self.cs = cloudscraper.create_scraper(
            browser={"browser": "chrome", "platform": "windows", "mobile": False}
        )
        self.cs.headers.update({"Accept-Language": "pt-BR,pt;q=0.9"})
        self.driver = None

    def _get_driver(self):
        """Lazy init do Selenium driver."""
        if not self.driver:
            import os
            print("[OLX] Iniciando Chrome...", flush=True)
            # Headless no CI, visível localmente
            headless = os.getenv("CI", "") == "true"
            self.driver = create_driver(headless=headless)
        return self.driver

    def close(self):
        """Fecha o driver."""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def _wait(self, min_s=0.5, max_s=1.5):
        time.sleep(random.uniform(min_s, max_s))

    def _fetch_cs(self, url: str, retries: int = 2) -> str | None:
        """GET com cloudscraper (para sitemaps XML - não protegidos por JS)."""
        for attempt in range(1, retries + 1):
            try:
                self._wait(0.3, 1.0)
                resp = self.cs.get(url, timeout=20)
                resp.raise_for_status()
                if url.endswith(".gz"):
                    return gzip.decompress(resp.content).decode("utf-8")
                return resp.text
            except Exception:
                if attempt < retries:
                    time.sleep(2 ** attempt)
        return None

    def _fetch_selenium(self, url: str) -> str | None:
        """GET com Selenium (para páginas protegidas por Cloudflare)."""
        driver = self._get_driver()
        try:
            html = fetch_page(driver, url)
            return html if html else None
        except Exception as e:
            print(f"[OLX] Erro Selenium fetch {url}: {e}", flush=True)
            return None

    # ─── Fase 1a: Sitemap → regiões ──────────────────────────────

    def _parse_locs(self, xml: str) -> list[str]:
        try:
            root = ElementTree.fromstring(xml)
        except ElementTree.ParseError:
            return []
        ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
        return [el.text.strip() for el in root.findall(f".//{{{ns}}}loc") if el.text]

    def get_region_urls(self, uf: str, contract_type: str = "venda") -> list[str]:
        """Sitemap do estado → URLs de busca de imóveis por região."""
        index_url = f"https://www.olx.com.br/{uf.lower()}/sitemap_index.xml"

        # Tenta cloudscraper primeiro (mais rápido)
        xml = self._fetch_cs(index_url)
        # Se falhar, tenta Selenium
        if not xml:
            print(f"[OLX] {uf.upper()}: cloudscraper falhou no sitemap, tentando Selenium...", flush=True)
            xml = self._fetch_selenium(index_url)

        if not xml:
            return []

        sub_urls = self._parse_locs(xml)
        prefix = f"https://www.olx.com.br/imoveis/{contract_type}/"

        results = []
        for sub_url in sub_urls:
            # Sub-sitemaps: tenta cloudscraper, fallback Selenium
            sub_xml = self._fetch_cs(sub_url)
            if not sub_xml:
                sub_xml = self._fetch_selenium(sub_url)
            if not sub_xml:
                continue
            for loc in self._parse_locs(sub_xml):
                if loc.startswith(prefix):
                    results.append(loc)

        print(f"[OLX] {uf.upper()}: {len(results)} regiões no sitemap", flush=True)
        return results

    # ─── Fase 1b: Paginação por região → links ───────────────────

    def scrape_region(self, search_url: str) -> list[str]:
        """Pagina uma região e extrai links de anúncios (Selenium)."""
        all_links = set()
        page = 1

        while page <= 50:
            url = f"{search_url}?o={page}"
            html = self._fetch_selenium(url)
            if not html:
                break

            # Links OLX: https://XX.olx.com.br/.../imoveis/...NUMERO
            links = re.findall(r'href="(https://\w+\.olx\.com\.br/[^"]*\d{7,})"', html)
            new_links = set(links) - all_links

            if not new_links:
                break

            all_links.update(new_links)
            page += 1

        return list(all_links)

    # ─── Fase 2: Selenium → anúncio individual ───────────────────

    def scrape_listing(self, url: str) -> dict | None:
        """Visita anúncio com Selenium e extrai dados completos."""
        driver = self._get_driver()

        try:
            html = fetch_page(driver, url)
        except Exception as e:
            print(f"[OLX] Erro Selenium {url}: {e}", flush=True)
            return None

        if is_expired(html):
            return {"portal": "olx", "url": url, "status_anuncio": "inactive"}

        soup = BeautifulSoup(html, "html.parser")

        # Tenta initial-data (mais completo)
        data = self._extract_initial_data(soup)
        if data:
            return self._parse_ad(data, url)

        # Tenta __NEXT_DATA__
        match = re.search(
            r'<script\s+id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL
        )
        if match:
            try:
                next_data = json.loads(match.group(1))
                ad = next_data.get("props", {}).get("pageProps", {}).get("ad", {})
                if ad:
                    return self._parse_ad({"ad": ad}, url)
            except json.JSONDecodeError:
                pass

        # Tenta JSON-LD
        json_ld = self._extract_json_ld(soup)
        if json_ld:
            return self._parse_json_ld(json_ld, html, url)

        return None

    def _extract_initial_data(self, soup: BeautifulSoup) -> dict | None:
        """Extrai initial-data (payload completo OLX)."""
        tag = soup.find("script", {"id": "initial-data"})
        if tag and tag.get("data-json"):
            try:
                raw = html_module.unescape(tag["data-json"])
                return json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                pass
        return None

    def _extract_json_ld(self, soup: BeautifulSoup) -> dict | None:
        for script in soup.find_all("script", {"type": "application/ld+json"}):
            try:
                return json.loads(script.string)
            except (json.JSONDecodeError, TypeError):
                continue
        return None

    # ─── Parsers ──────────────────────────────────────────────────

    def _parse_ad(self, data: dict, url: str) -> dict:
        """Parse do initial-data ou __NEXT_DATA__."""
        ad = data.get("ad", data)
        location = ad.get("location", {})
        props = {p.get("name", ""): p.get("value", "") for p in ad.get("properties", [])}

        # Preço
        price_str = str(ad.get("priceValue") or ad.get("price") or "")
        price_str = price_str.replace("R$ ", "").replace(".", "").replace(",", ".")
        try:
            preco = float(price_str) if price_str else None
        except ValueError:
            preco = None

        area = self._to_float(props.get("size"))

        # Data
        created = ""
        if ad.get("listTime"):
            try:
                created = datetime.fromtimestamp(
                    int(ad["listTime"]) / 1000, tz=timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
            except (ValueError, OSError):
                pass

        # Fotos
        images = ad.get("images", [])
        fotos = "|".join([img.get("original", img.get("url", ""))
                         for img in images if isinstance(img, dict)])

        return {
            "portal": "olx",
            "url": url,
            "titulo": ad.get("subject"),
            "descricao": (ad.get("body") or "")[:2000],
            "preco": preco,
            "tipo": (props.get("real_estate_type") or "").lower() or None,
            "area_construida": area,
            "area_terreno": self._to_float(props.get("land_area")),
            "quartos": self._to_int(props.get("rooms")),
            "suites": self._to_int(props.get("suites")),
            "banheiros": self._to_int(props.get("bathrooms")),
            "vagas": self._to_int(props.get("garage_spaces")),
            "preco_condominio": self._to_float(props.get("condominio")),
            "iptu": self._to_float(props.get("iptu")),
            "preco_por_m2": round(preco / area, 2) if preco and area and area > 0 else None,
            "rua": location.get("address"),
            "bairro": location.get("neighbourhood"),
            "cidade": location.get("municipality"),
            "estado": location.get("uf"),
            "cep": location.get("zipcode"),
            "latitude": location.get("mapLati") or location.get("mapLat"),
            "longitude": location.get("mapLong") or location.get("mapLng"),
            "zona": location.get("zone"),
            "fotos_urls": fotos or None,
            "image_count": len(images),
            "finalidade": "venda",
            "data_publicacao": created or None,
            "listing_id": str(ad.get("listId", "")) or None,
            "anunciante_nome": ad.get("professionalAd", {}).get("name") if ad.get("professionalAd") else None,
            "property_sub_type": props.get("real_estate_type"),
            "contract_type": "SALE",
            "status_anuncio": "active",
            "raw_json": json.dumps(data, ensure_ascii=False)[:5000],
        }

    def _parse_json_ld(self, data: dict, html: str, url: str) -> dict:
        """Fallback: parse JSON-LD."""
        obj = data.get("Object", {})
        location = data.get("location", {}).get("address", {})
        price_spec = data.get("priceSpecification", {})
        preco = self._to_float(price_spec.get("price"))

        images = obj.get("image", [])
        fotos = "|".join([img.get("contentUrl", "") for img in images if img.get("contentUrl")])
        area = self._extract_int_html(r'(\d+)\s*m²', html)

        return {
            "portal": "olx",
            "url": url,
            "titulo": obj.get("name"),
            "descricao": re.sub(r'<[^>]+>', '', obj.get("description", ""))[:2000],
            "preco": preco,
            "area_construida": area,
            "quartos": self._extract_int_html(r'(\d+)\s*[Qq]uarto', html),
            "banheiros": self._extract_int_html(r'(\d+)\s*[Bb]anheiro', html),
            "vagas": self._extract_int_html(r'(\d+)\s*[Vv]aga', html),
            "preco_por_m2": round(preco / area, 2) if preco and area and area > 0 else None,
            "cidade": location.get("addressLocality"),
            "estado": location.get("addressRegion"),
            "cep": location.get("postalCode"),
            "fotos_urls": fotos or None,
            "image_count": len(images),
            "finalidade": "venda",
            "anunciante_nome": data.get("seller", {}).get("name"),
            "status_anuncio": "active",
            "raw_json": json.dumps(data, ensure_ascii=False)[:5000],
        }

    # ─── Helpers ──────────────────────────────────────────────────

    def _to_float(self, val) -> float | None:
        if not val: return None
        try: return float(str(val).replace(".", "").replace(",", "."))
        except ValueError: return None

    def _to_int(self, val) -> int | None:
        if not val: return None
        m = re.search(r'(\d+)', str(val))
        return int(m.group(1)) if m else None

    def _extract_int_html(self, pattern: str, html: str) -> int | None:
        m = re.search(pattern, html)
        return int(m.group(1)) if m else None
