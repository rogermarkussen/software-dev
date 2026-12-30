---
name: project-goals
description: Målene i prioritert rekkefølge og grensene som avgjør om noe er godt nok. Les når du prioriterer, skriver hva ferdig betyr, eller rapporterer resultater.
---

# Prosjektmål

**Formålet:** et nytt prosjekt, uansett språk og type, skal komme raskt i gang med en flyt der agentene kan jobbe mest mulig selvstendig, og der feil stoppes før de lander. Oppsettet skal bli bedre av seg selv, så lenge prosjektet lever.

**Ikke mål:** ferdige oppsett for alle språk, å erstatte GitHub, egne agentroller, eller å bli et produkt for andre.

## Mål i prioritert rekkefølge

| # | Mål | Grense | Slik måles det |
|---|---|---|---|
| 1 | Feil stoppes før de lander | Alle plantede feil stoppes, og flere avviste kandidater enn rettinger etterpå | Prøven i skillen `nytt-prosjekt`, og avvisninger mot commiter som retter noe som alt har landet |
| 2 | Agentene jobber selvstendig | Minst 8 av de 10 siste oppgavene landet uten hjelp underveis | Oppgavene der et menneske måtte svare, rette eller starte på nytt |
| 3 | Oppsettet blir bedre underveis | Ingen feil av samme slag skjer en tredje gang, og hjelp per 10 oppgaver går ned | Sporene i prosjektet, runde mot runde |
| 4 | Kjernen passer alle prosjekter | To svært ulike prosjekter startet uten å endre kjernen | Endringer i `nytt-prosjekt` som et prosjekt tvang fram |
| 5 | Rask start | Under én time fra beskrivelse til første landing, uten rettinger for hånd | Tiden fra første svar til første commit på `main` |
| 6 | Lite å vedlikeholde | Skillen `nytt-prosjekt` under 200 linjer | `wc -l .agents/skills/nytt-prosjekt/*` |

Hjelp underveis er ikke det samme som valg mennesket skal ta. Godkjenninger som følger av autonominivået, teller ikke.

## Grensene i dette repoet

- `main` har 0 røde commiter.
- `just sjekk` tar under 10 s, og porten på GitHub under 120 s.
- `verktoy/` er under 900 linjer og utvides ikke mens kjernen skrives.

## Slik bruker du dem

- Tjener oppgaven ingen av målene, er den nytt omfang. Si det før du bygger.
- Et lavere mål forbedres aldri på bekostning av et høyere.
- «Ferdig» er en påstand som kan slå feil, med en kommando som viser det.
- Rapporter tall før og etter, og hvor de kommer fra. Er noe ikke målt, skriver du «ikke målt».

Roger eier målene. Foreslå endringer med tallet som begrunner dem.
