"""
Scraper OLX Brasil — Sitemap + Regiões + Anúncios individuais.

Uso:
    python main.py --uf SP --limit 10
    python main.py --all
"""

import argparse
from scraper import OLXScraper


def main():
    parser = argparse.ArgumentParser(description="Scraper OLX Imóveis")
    parser.add_argument("--uf", type=str, help="UF (ex: SP, RJ, MG)")
    parser.add_argument("--all", action="store_true", help="Todos os estados")
    parser.add_argument("--limit", type=int, help="Limite total de anúncios")
    parser.add_argument("--reset", action="store_true", help="Resetar progresso")

    args = parser.parse_args()

    if not args.uf and not args.all:
        parser.print_help()
        return

    scraper = OLXScraper()
    db = scraper.db

    if args.reset:
        for uf in scraper.ALL_UFS:
            db.save_progress(uf.upper(), 1)
        print("[*] Progresso resetado", flush=True)

    ufs = scraper.ALL_UFS if args.all else [args.uf.lower()]
    total_saved = 0

    for uf in ufs:
        progress = db.get_progress(uf.upper())
        if progress == -1:
            print(f"[{uf.upper()}] Concluído, pulando...", flush=True)
            continue

        print(f"\n{'='*50}", flush=True)
        print(f"OLX - {uf.upper()}", flush=True)
        print(f"{'='*50}", flush=True)

        # Fase 1a: sitemap → regiões
        region_urls = scraper.get_region_urls(uf)
        if not region_urls:
            print(f"[{uf.upper()}] Sem regiões no sitemap, pulando...", flush=True)
            db.save_progress(uf.upper(), -1)
            continue

        # Fase 1b: para cada região, pagina e coleta links
        print(f"[{uf.upper()}] Fase 1b: paginando {len(region_urls)} regiões...", flush=True)
        all_ad_links = []
        seen_urls = set()

        for i, region_url in enumerate(region_urls):
            links = scraper.scrape_region(region_url)
            for link in links:
                if link not in seen_urls:
                    seen_urls.add(link)
                    all_ad_links.append(link)

            if (i + 1) % 10 == 0:
                print(f"  Regiões: {i+1}/{len(region_urls)} | Links: {len(all_ad_links)}", flush=True)

        print(f"[{uf.upper()}] {len(all_ad_links)} links únicos coletados", flush=True)

        # Fase 2: scraping individual com Selenium
        print(f"[{uf.upper()}] Fase 2: scraping individual...", flush=True)
        saved = 0

        for i, ad_url in enumerate(all_ad_links):
            data = scraper.scrape_listing(ad_url)
            if data and db.save_anuncio(data):
                saved += 1
                total_saved += 1

            if (i + 1) % 10 == 0:
                print(f"  Anúncios: {i+1}/{len(all_ad_links)} | Salvos: {saved}", flush=True)

            if args.limit and total_saved >= args.limit:
                print(f"\nLimite de {args.limit} atingido.", flush=True)
                scraper.close()
                return

        db.save_progress(uf.upper(), -1)
        print(f"[{uf.upper()}] Concluído: {saved} anúncios salvos", flush=True)

    scraper.close()
    print(f"\n{'='*50}", flush=True)
    print(f"TOTAL: {total_saved} anúncios salvos", flush=True)
    print(f"{'='*50}", flush=True)


if __name__ == "__main__":
    main()
