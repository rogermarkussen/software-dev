# software-dev

Rammeverk som starter nye prosjekter med prinsipper, sjekker, skills og landing på plass. Det bygges med sin egen løype: alt her lander på `main` gjennom køen, uten pull requests.

## Kommandoene

Kjør dem med `mise exec -- just <navn>`, eller bare `just <navn>` når `just` er installert.

| Kommando | Når |
|---|---|
| `just rett` | Etter hver endring |
| `just sjekk` | Etter hver endring, tar sekunder |
| `just test tests/test_ko.py` | Når du jobber med den delen |
| `just land '<oppgave>' <modell>` | Når du er ferdig. Kjører porten og sender grenen som kandidat |
| `just kandidater` | Hva hver kandidat venter på |
| `just ko` | Lander det som er kontrollert |

## Fra oppgave til `main`

1. Lag en gren: `git switch -c <navn> origin/main`. Er flere i gang samtidig, bruker hver sitt worktree.
2. Bygg, med en test som er rød uten endringen.
3. `just land`. Oppgaven er det du ble bedt om, ikke det du gjorde. Modellen er din egen, for eksempel `claude-opus-5-6`.
4. En modell fra en annen familie følger skillen `kontroll`. Den får bare navnet på kandidaten.
5. `just ko`. Avvises kandidaten, ligger den på en gren under `avvist`, og grunnen står på commiten. Rett på din egen gren, og kjør `just land` på nytt.

## Forbud

- Push aldri til `main`, og rør aldri regelsettene, nøklene eller innstillingene i repoet. Bare Roger endrer dem.
- Kontroller aldri din egen kandidat, og skriv aldri en dom på vegne av en annen modell.
- Slå aldri av en sjekk og slett aldri en test for å få grønt. Er det riktig likevel, skriver du `Unntak: <regel>: <grunn>` nederst i commit-meldingen. Reglene heter `svekket`, `tak` og `rod`, og kontrolløren vurderer grunnen.
- Kjør aldri en rød port på nytt for å få den grønn. En ustabil test er en feil som skal rettes.
- Ingen nye avhengigheter uten ja fra Roger.
- Repoet er offentlig: ingen interne navn, adresser, data eller hemmeligheter.

## Hvor ting står

- `rammeverk.toml`: risikonivå, kritiske stier, tak og tidsgrenser. Køen leser den fra `main`.
- `verktoy/`: køen, porten og låsen. `regler/`: egne regler for `ast-grep`.
- `docs/landing.md`: hvordan køen og låsen virker.
- `docs/beslutninger.md`: valgene og hvorfor, én linje per valg.
- Skillene i `.agents/skills/` sier hvordan du velger, måler, undersøker og kontrollerer.
