"""
Scraper OLX Imóveis - Brasil
Coleta via scraping de listagem + JSON-LD individual.

Uso:
    python main.py --estado SP --limit 10
    python main.py --all-estados
    python main.py --all-estados --reset
"""

import argparse
import json
import os
from scraper import OLXScraper
from config import ESTADOS_URL

PROGRESS_FILE = "progress.json"


def load_progress() -> dict:
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            return json.load(f)
    return {}


def save_progress(progress: dict):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Scraper OLX Imóveis")
    parser.add_argument("--estado", type=str, help="Estado (ex: SP, RJ, MG)")
    parser.add_argument("--all-estados", action="store_true", help="Todos os estados")
    parser.add_argument("--limit", type=int, help="Limite de anúncios por estado")
    parser.add_argument("--reset", action="store_true", help="Resetar progresso")

    args = parser.parse_args()

    if not args.estado and not args.all_estados:
        parser.print_help()
        return

    if args.reset and os.path.exists(PROGRESS_FILE):
        os.remove(PROGRESS_FILE)
        print("[*] Progresso resetado")

    scraper = OLXScraper()
    progress = load_progress()

    if args.all_estados:
        estados = list(ESTADOS_URL.keys())
    else:
        estados = [args.estado.upper()]

    total_saved = 0

    for estado in estados:
        start_page = progress.get(estado, 1)

        if start_page == -1:
            print(f"[{estado}] Já concluído, pulando...")
            continue

        if start_page > 1:
            print(f"[{estado}] Continuando da página {start_page}...")

        saved, last_page = scraper.run(
            estado=estado,
            start_page=start_page,
            limit=args.limit,
        )
        total_saved += saved

        progress[estado] = last_page
        save_progress(progress)

    print(f"\n{'='*50}")
    print(f"TOTAL GERAL: {total_saved} anúncios salvos no Turso")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
