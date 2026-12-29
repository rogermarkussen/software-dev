# Landing på `main` uten pull requests

```mermaid
flowchart LR
  B["Gren"] -->|just land| K["kandidat/navn"]
  K -->|just dom| D["Dom fra en annen modellfamilie"]
  D -->|just ko| P["ko/sha: porten på GitHub"]
  P -->|grønn| M["main"]
  P -->|rød| A["avvist/navn-sha"]
```

## Kandidaten

`just land` kjører porten lokalt, samler grenen til én commit oppå `main` og skyver den til `kandidat/<gren>`. Commiten har oppgaven og byggeren som faste linjer nederst.

## Dommen

En dom er en status på commiten, `kontroll/<modell>`, med teksten som kommentar samme sted. Den gjelder bare den commiten, så en endret kandidat trenger en ny. Risikonivået avgjør antallet: ingen på `lett`, én på `vanlig` og to på `kritisk`, alltid fra andre familier enn byggerens.

## Køen

`just ko` kjører koden slik den er på `main`, ikke slik den er på grenen din.

1. Den tar høyst tre kandidater. En kandidat som endrer en kritisk sti, går alene.
2. Den legger dem oppå hverandre på `main`, én commit per kandidat, uten arbeidskopi og uten merge-commiter.
3. Hver commit i kjeden skyves til `ko/<sha>`, og porten kjøres på alle samtidig.
4. Køen leser kandidatene og dommene på nytt. Er en kandidat avvist eller erstattet i mellomtiden, stopper kjeden der.
5. Commitene fram til den første røde lander. Den røde avvises, og resten prøves på nytt oppå det som landet.

Køen husker commiten den prøvde under `refs/ko/provd/` til kandidaten er landet eller avvist. Blir den avbrutt, henter den svaret for den samme commiten fra GitHub, så en rød kandidat ikke får en ny sjanse. Minnet ligger i klonen, og det gjør også nøkkelen til `main`. Køen kan derfor bare lande fra klonen der `just las` er kjørt. Har den landet ny kode for seg selv, starter den på nytt med den.

En konflikt med en annen kandidat er ikke grunn til avvisning, bare en konflikt med `main`. Er fila flyttet på `main`, regnes det også som konflikt, så en endring aldri følger med inn i en mappe med strengere krav. En kandidat som ikke får svar fra porten, verken lander eller avvises, og køen stopper der. De grønne foran den lander, for de er prøvd uten den.

## Låsen

`just las` lager en egen nøkkel til køen og to regelsett på GitHub:

- **Hvem:** ingen kan oppdatere `main`, unntatt nøkkelen til køen.
- **Vilkår:** sjekken `port` fra GitHub Actions må være grønn på akkurat den commiten. Historikken er lineær, og `main` kan ikke overskrives eller slettes. Ingen slipper forbi, heller ikke køen.

Nøkkelen ligger utenfor repoet, under `~/.config/ko/`. `just las-prov` prøver å komme forbi begge.

Prøvd på GitHub.com 29.12.2026. Begge forsøkene ble avvist:

| Forsøk | Svaret fra GitHub |
|---|---|
| Innloggingen til eieren, rett til `main` | `Cannot update this protected ref` og `Required status check "port" is expected` |
| Nøkkelen til køen, uten grønn port | `Required status check "port" is expected` |

## Porten

GitHub kjører porten slik den er på `main` før endringen, mot koden til kandidaten. En kandidat kan derfor ikke gjøre porten svakere for seg selv. Endrer den porten, må også den nye porten være grønn.

Selve arbeidsflyten, `port.yml`, leser GitHub fra kandidaten. Det samme gjelder oppsettet til Ruff og reglene i `regler/`. Der er det kontrolløren som passer på, og `just kontroll` viser hvilke kritiske filer som endres.

Endres koden under `krever_test` i `rammeverk.toml`, må minst én ny eller endret test være rød uten endringen. Rydding som ikke endrer oppførsel, trenger `Unntak: rod: <grunn>`.

## Det låsen ikke stopper

Den som er administrator på GitHub, kan slå den av. Agenter på samme maskin kan bruke innloggingen til eieren, så låsen verner mot feil og snarveier, ikke mot en agent som vil forbi. Det krever en egen innlogging til agentene, uten administratortilgang.
