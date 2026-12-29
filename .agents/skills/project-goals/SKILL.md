---
name: project-goals
description: Målene i prioritert rekkefølge og grensene som avgjør om noe er godt nok. Les når du prioriterer, skriver hva ferdig betyr, eller rapporterer resultater.
---

# Prosjektmål

**Formålet:** et nytt prosjekt skal gå fra beskrivelse til første landing uten at noen retter noe for hånd.

**Ikke mål:** å støtte alle språk, å erstatte GitHub, å ha egne agentroller, eller å bli et produkt for andre.

## Mål i prioritert rekkefølge

| # | Mål | Grense | Slik måles det |
|---|---|---|---|
| 1 | `main` er alltid grønn | 0 røde commiter | `git log main` mot sjekken `port` på hver commit |
| 2 | Feil fanges før `main` | Flere avviste kandidater enn rettinger etterpå | Grenene under `avvist` mot commiter som retter noe som alt har landet |
| 3 | Sjekkene er raske | `just sjekk` under 10 s, porten på GitHub under 120 s | Tidene de skriver ut, og kjøringene på GitHub |
| 4 | Et nytt prosjekt starter uten håndarbeid | 0 rettinger for hånd | Måles fra trinn 2, når guiden finnes |
| 5 | Lite å vedlikeholde | `verktoy/` under 800 linjer | `wc -l verktoy/*.py` |

## Slik bruker du dem

- Tjener oppgaven ingen av målene, er den nytt omfang. Si det før du bygger.
- Et lavere mål forbedres aldri på bekostning av et høyere.
- «Ferdig» er en påstand som kan slå feil, med en kommando som viser det.
- Rapporter tall før og etter, og hvor de kommer fra. Er noe ikke målt, skriver du «ikke målt».

Roger eier målene. Foreslå endringer med tallet som begrunner dem.
