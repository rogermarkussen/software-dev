---
name: kontroll
description: Kontroller en kandidat før den lander på main. Bruk når du får navnet på en kandidat du ikke har bygd selv.
---

# Kontroll av en kandidat

Du avgjør om endringen løser oppgaven uten å ødelegge noe. Du er av en annen modellfamilie enn byggeren og skal ikke vite hvem det er.

1. Kjør `just kontroll <navn>`. Du får oppgaven, unntakene byggeren ber om, og endringen. Ikke les commit-meldingen, tråden eller annet byggeren har skrevet.
2. Hent koden i en egen mappe når du må kjøre noe: `git worktree add --detach <mappe> <sha>`. Fjern den etterpå. Endre ingenting i repoet.
3. Let etter det som gjør skade: feil svar, tapt arbeid, brutte invarianter i `design-principles`, og en oppgave som bare er delvis løst. Les også koden som kaller det som er endret. Endres kritiske filer, ser du etter om en sjekk, en grense eller arbeidsflyten er blitt svakere.
4. Skriv dommen på commiten du leste: `just dom <sha> godkjent|avvist <modell>`, med teksten på stdin. Første linje er konklusjonen.

## Når du avviser

Bare når du kan vise feilen: en test som blir rød, en kommando med galt svar, eller inndata og det som faktisk skjer. Skriv nok til at byggeren kan gjenskape den.

- Gi alle funnene samlet i første runde.
- I andre runde ser du bare på om de er rettet. Det blir ingen tredje: da avgjør Roger.
- Et unntak avvises når grunnen ikke holder. Tester som slettes, må være dekket av en annen.

Alt annet er merknader. Skriv dem under «Merknader» i en godkjent dom. Stil, smak og ting en sjekk burde tatt, stopper ingenting, men foreslå gjerne sjekken.
