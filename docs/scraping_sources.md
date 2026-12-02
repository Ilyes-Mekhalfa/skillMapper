# Scraping sources

| source | base URL | robots.txt result (2026-12-01) | ToS reviewed by team (☐) | decision | notes |
|---|---|---|---|---|---|
| emploitic | https://emploitic.com | Generic `User-agent: *` allows all paths except `/partenaires/`. A sitemap is published at `/sitemap.xml`. | ☐ | Live scraper disabled pending server-rendered listing verification and team ToS review | Listing pages inspected at `/`, `/offres-d-emploi`, and `/offres-demploi` did not expose ad cards in server-rendered HTML; `/offres-demploi` returned 404. |
