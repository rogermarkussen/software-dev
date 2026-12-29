---
name: design-principles
description: Les før et valg om arkitektur, omfang, avhengigheter eller avveininger, og når to rimelige løsninger står mot hverandre.
---

# Designprinsipper

Fila har bare det som krever skjønn. Det sjekkene stopper, står ikke her.

## Rekkefølgen når to hensyn står mot hverandre

Riktig, enkelt, raskt, pent.

## Invarianter

Disse brytes aldri for å bli ferdig. Krever oppgaven det, stopper du og sier fra.

| Invariant | Håndheves av |
|---|---|
| Bare køen skriver til `main` | Regelsettet på GitHub |
| Commiten som lander, er nøyaktig den som ble testet | Porten kjøres på commiten, og GitHub krever svaret på den |
| Manglende svar er ikke grønt, og fører ikke til avvisning | `tests/test_ko.py` |
| Ingen kandidat avvises på grunn av en annen | `tests/test_ko.py` |
| Den som bygger, dømmer ikke | Køen krever en dom fra en annen modellfamilie |

## Avveininger

- **Umulig foran sjekk, sjekk foran tekst.** Kan feilen gjøres umulig med en type, en grense eller ved å fjerne noe, gjør du det. Ellers lager du en sjekk. Tekst er siste utvei.
- **Før `main` foran etterpå.** En feil som fanges tidlig, når ingen andre.
- **Slette foran å legge til.** At noe finnes, er ingen grunn til å bygge videre på det.
- **Én vei foran to.** Hver oppgave har én kommando, og hver opplysning ett sted.
- **Krasj foran å skjule.** Ingen reserveløsninger som later som det gikk bra. Unntakene er tilgang, validering og data som ikke kan gå tapt.
- **En ny abstraksjon** krever to steder som trenger den i dag.

## Avgjør selv, eller spør

- **Kan gjøres om:** avgjør selv med prinsippene, og skriv én linje i `docs/beslutninger.md` når valget binder andre.
- **Kan ikke gjøres om:** spør først. Det gjelder sletting av data, tilgang, nøkler, regelsett, betaling, publisering og alt andre mennesker ser.

## Slik endres prinsippene

- En endring kommer fra en feil som har skjedd to ganger, eller en retting fra Roger. Skriv hvilken.
- Et prinsipp må være konkret nok til å avvise en endring på ti sekunder. Ellers slettes det.
- Kan en sjekk overta, blir det en sjekk, og linja her strykes.
