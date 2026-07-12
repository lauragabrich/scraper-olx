# Scraper OLX Imóveis - Brasil

Coleta todos os anúncios de venda de imóveis da OLX no Brasil via estratégia Sitemap → Regiões → Selenium.

## Abordagem técnica

### Fase 1a: Sitemap → regiões geográficas (cloudscraper)

O sitemap por estado (`/{uf}/sitemap_index.xml`) contém URLs de páginas de busca pré-configuradas por região:
```
/imoveis/venda/estado-rj/zona-sul
/imoveis/venda/estado-sp/grande-campinas
/imoveis/venda/estado-mg/belo-horizonte-e-regiao
```

Cada região tem poucos resultados → sem limite de paginação.

### Fase 1b: Paginação por região → links de anúncios (cloudscraper)

Para cada região, pagina (`?o=1`, `?o=2`...) e extrai links de anúncios individuais via regex no HTML.

### Fase 2: Scraping individual (Selenium)

Visita cada anúncio com **undetected-chromedriver** (bypassa Cloudflare) e extrai o payload completo do:
1. `initial-data` (script tag com data-json — mais completo)
2. `__NEXT_DATA__` (fallback)
3. JSON-LD (último recurso)

### Por que Selenium?

A OLX usa Cloudflare + renderização JavaScript. O `initial-data` (que contém TODOS os dados do anúncio incluindo coordenadas, data de publicação, tipo de imóvel, etc.) só aparece depois da execução do JavaScript — não é acessível com requests puro.

## Dados coletados

| Categoria | Campos |
|-----------|--------|
| Preço | preço, condomínio, IPTU, preço/m² |
| Características | área construída, área terreno, quartos, suítes, banheiros, vagas, tipo |
| Localização | rua, bairro, cidade, estado, CEP, latitude, longitude, zona |
| Temporalidade | data de publicação (listTime), data de coleta |
| Qualitativo | descrição, fotos, image_count |
| Anunciante | nome, telefone |
| Metadata | listing_id, property_sub_type, contract_type, status |
| Backup | raw_json (primeiros 5KB do payload) |
| Controle | imovel_disponivel, imovel_atualizado (preenchidos depois) |

## Uso

```bash
pip install -r requirements.txt
python main.py --uf RJ --limit 10
python main.py --all
python main.py --all --reset
```

## GitHub Actions

Roda a cada 6h automaticamente com Chrome headless.
- Secrets: `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`
- Chrome é instalado automaticamente no runner
- Concurrency garante que só uma execução roda por vez

## Cobertura

- ✅ 27 estados
- ✅ Todas as regiões geográficas do sitemap (milhares por estado)
- ✅ Sem limite de paginação (cada região é pequena)
- ✅ Data de publicação via listTime
- ✅ Coordenadas via mapLati/mapLong

## Limitações

- Selenium é mais lento (~3-5s por anúncio)
- Chrome headless consome mais memória
- Cloudflare pode eventualmente bloquear
- OLX pode mudar a estrutura do HTML/JS sem aviso
