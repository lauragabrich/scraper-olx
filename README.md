# Scraper OLX Imóveis

Coleta anúncios de imóveis da OLX via scraping HTML + JSON-LD.

## Como funciona

1. Acessa páginas de listagem por estado
2. Extrai links de anúncios individuais
3. Para cada anúncio, extrai dados via JSON-LD estruturado
4. Salva no Turso (banco separado)
5. Roda automaticamente via GitHub Actions a cada 6h

## Dados coletados

- Preço, condomínio, IPTU, preço/m²
- Área, quartos, banheiros, vagas, tipo
- Bairro, cidade, estado, CEP
- Título, descrição, fotos
- JSON bruto completo (raw_json)

## Uso

```bash
pip install -r requirements.txt
python main.py --estado SP --limit 10
python main.py --all-estados
```

## Limitações

- OLX usa Cloudflare — pode bloquear após muitas requests
- Datas de publicação não disponíveis (OLX esconde)
- ~100 páginas visíveis por estado (~3.000 anúncios/estado)
- Scraping individual é lento (~3-5s por anúncio)
