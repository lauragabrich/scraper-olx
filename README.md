# Scraper OLX Imóveis - Brasil

Coleta anúncios via estratégia Sitemap → Regiões → Paginação → Anúncio individual.

## Estratégia (3 fases)

### Fase 1a: Sitemap → URLs de regiões
```
/{uf}/sitemap_index.xml → sub-sitemaps → URLs de busca por região
Ex: /imoveis/venda/estado-rj/zona-sul
    /imoveis/venda/estado-sp/grande-campinas
```
O sitemap lista todas as regiões geográficas. Cada região tem poucos resultados → sem limite de paginação.

### Fase 1b: Paginação por região → links de anúncios
```
/imoveis/venda/estado-rj/zona-sul?o=1
/imoveis/venda/estado-rj/zona-sul?o=2
...
```
Extrai links e datas de publicação (`listTime`) do `__NEXT_DATA__`.

### Fase 2: Scraping individual
Visita cada anúncio e extrai dados completos do:
1. `initial-data` (payload mais completo)
2. `__NEXT_DATA__` (fallback)
3. JSON-LD (último recurso)

## Dados coletados

- Preço, condomínio, IPTU, preço/m²
- Área, quartos, banheiros, vagas, tipo
- Bairro, cidade, estado, CEP, coordenadas
- Título, descrição, fotos
- **Data de publicação** (via listTime do __NEXT_DATA__)
- Nome do anunciante
- JSON parcial como backup

## Uso

```bash
pip install -r requirements.txt
python main.py --uf SP --limit 10
python main.py --all
```

## Vantagens dessa abordagem

- Sem limite de paginação (cada região tem poucos resultados)
- Data de publicação disponível (via listTime)
- Cobertura completa por região geográfica
- Não depende de Selenium (cloudscraper puro)
