# Scraper OLX Imóveis - Brasil (execução local)

Coleta anúncios de venda da OLX via Sitemap (regiões) + Selenium com Chrome visível.

## Como rodar

### 1. Clonar e instalar
```bash
git clone https://github.com/lauragabrich/scraper-olx.git
cd scraper-olx
pip install -r requirements.txt
```

### 2. Criar arquivo .env
```
TURSO_DATABASE_URL=libsql://olx-lauragabrich.aws-us-west-2.turso.io
TURSO_AUTH_TOKEN=seu-token-aqui
```

### 3. Rodar
```bash
python main.py --uf SP --limit 10    # Teste com 10 anúncios
python main.py --all                  # Todos os estados
python main.py --uf RJ               # Só um estado
```

**Requisitos**: Chrome instalado, Python 3.11+

## Como funciona

### Fase 1a: Sitemap → regiões (cloudscraper)
```
/{uf}/sitemap_index.xml → sub-sitemaps → URLs de busca por região
Ex: /imoveis/venda/estado-sp/grande-campinas
```

### Fase 1b: Paginação por região → links (Selenium)
```
/imoveis/venda/estado-sp/grande-campinas?o=1
→ extrai links de anúncios individuais
```

### Fase 2: Scraping individual (Selenium)
```
Visita cada anúncio → extrai initial-data (payload JSON completo)
→ preço, área, quartos, coordenadas, data publicação, fotos, etc.
```

## Por que execução local?

A OLX usa Cloudflare que bloqueia:
- IPs de datacenter (GitHub Actions, VPS)
- Chrome headless (sem janela)

Só funciona com Chrome visível + IP residencial.

## Dados coletados

- Preço, condomínio, IPTU, preço/m²
- Área, quartos, suítes, banheiros, vagas, tipo
- Rua, bairro, cidade, estado, CEP, latitude, longitude, zona
- Título, descrição, fotos, image_count
- Data de publicação (listTime)
- Nome do anunciante, listing_id
- raw_json (backup)
- imovel_disponivel, imovel_atualizado (controle)

## Progresso

Salvo no banco Turso. Se parar (`Ctrl+C`), roda de novo e continua de onde parou.
