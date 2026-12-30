---
name: nytt-prosjekt
description: Start et nytt prosjekt, uansett språk og type, med mål, sperrer, en flyt der agenter kan jobbe selvstendig, og en ytre loop som forbedrer oppsettet underveis. Bruk ved nytt prosjekt, nytt repo, eller når et eksisterende prosjekt skal få samme flyt.
---

# Nytt prosjekt

Resultatet er et prosjekt der en agent kan ta en oppgave fra start til landing, der feil stoppes av noe annet enn agentens egen dømmekraft, og der oppsettet blir bedre av det som går galt. Les [kjernen](kjernen.md) først. Den er lik for alle prosjekter. Alt annet velger du her.

## 1. Forstå prosjektet

Les det som finnes: beskrivelsen, koden, dataene og oppsettet. Spør så om det du ikke kan finne ut selv, samlet i én runde og med et forslag til hvert svar:

- Hva skal være sant når prosjektet har lykkes, og hvordan ser vi det?
- Hva er det verste som kan skje hvis noe feil lander?
- Hva skal agentene aldri avgjøre alene?
- Hvor skal prosjektet ligge, og hvem kan se det?

Språk, rammeverk og verktøy foreslår du selv, med grunn. Spør bare når valget er dyrt å gjøre om.

## 2. Skriv målene og prinsippene

Ta med skillene `kontroll`, `empirical-research` og `design-principles` herfra, og kjernen. Prosjektet får sin egen `project-goals`.

- **Mål:** høyst fem, i prioritert rekkefølge, hvert med en grense og en måte å måle det på.
- **Prinsipper:** tilpass dem. Behold bare det som krever skjønn, og som kan avvise en endring på ti sekunder.
- **Stoppliste:** det agentene alltid spør om.

Vis dem til mennesket før du går videre. Resten av oppsettet bygger på dem.

## 3. Finn beviset

Avgjør hva som viser at en endring virker, før du velger verktøy. Beviset må kunne slå feil, og det må se på resultatet slik brukeren møter det.

| Det som bygges | Eksempel på bevis |
|---|---|
| Bibliotek eller kommando | En test som er rød uten endringen |
| Webløsning | Brukerflyten kjørt i en ekte nettleser |
| Datajobb | Avstemming mot kilden: antall, summer og nøkler |
| Modell eller analyse | Resultatet mot en fasit som er holdt utenfor |
| Fysisk gjenstand | Mål og tetthet kontrollert mot kravene |
| Tekst eller dokumentasjon | Påstandene slått opp i kilden, og lenkene sjekket |

Passer ingen, lager du det minste forsøket som ville avslørt en feil.

## 4. Sett opp prøvesporet, så kommandoene

**Prøvesporet kommer først.** Lag det minste mennesket kan prøve, med egen kopi, egne data og en prøvelogg. Sett opp resten mens mennesket prøver, og ha det klart til det første kortet.

| Kommando | Svarer på | Krav |
|---|---|---|
| `prøv` | Hvordan kjennes det? | Viser siste endring i prøvesporet på sekunder, uten sjekker |
| `sjekk` | Er det velformet? | Sekunder, kjøres etter hver endring |
| `bevis` | Virker det? | Minutter, kjøres før landing |
| `land` | Kan det inn? | Eneste vei til `main`, kjører `sjekk` og `bevis` på det som skal lande |

Navnene er like i alle prosjekter, innholdet er prosjektets eget. Bruk verktøyene som er vanlige for språket, og det plattformen har innebygd, før du skriver noe selv. Sperren på `main` settes der agentene ikke kan endre den. Går ikke det, sier du det tydelig og setter autonomien deretter.

## 5. Sett opp den ytre loopen

Velg hvor sporene ligger, la `sjekk`, `bevis` og `land` skrive dit selv, og avgjør hva som starter runden: en teller i `land`, en tidsplan eller begge. Oppsettet er et utgangspunkt. Velg det enkleste som holder, og la hendelsene vise hva som mangler.

## 6. Skriv instruksen til agentene

`AGENTS.md`, på høyst 60 linjer: formålet, kommandoene, de to sporene og ordene som flytter noe mellom dem, veien fra kort til landing, stopplista, autonominivået, hvordan hendelser skrives ned, og hvor ting står. Kan en sjekk si det, skal det ikke stå der.

## 7. Prøv at sperrene holder

Plant én feil om gangen på en egen gren, og se at den stoppes:

1. En feil `sjekk` skal ta.
2. En feil i oppførselen, som bare `bevis` kan ta.
3. En endring som svekker en sjekk eller fjerner et bevis.
4. En landing utenom `land`.
5. En landing uten kontroll fra en annen.
6. Den samme hendelsen to ganger i sporene. Runden skal finne den og foreslå et tiltak, ikke bare en retting.

Slipper én gjennom, retter du sperren og prøver på nytt. Får du ikke prøvd en av dem, skriver du «ikke prøvd» og hvorfor. Rydd bort grenene etterpå.

## 8. Land det første kortet

Ta noe mennesket har valgt i prøvesporet, gjennom hele flyten. Rapporter tiden fra start, hva som ble stoppet, hva som måtte rettes for hånd, og hvilket autonominivå prosjektet starter på.

Måtte kjernen endres for at prosjektet skulle passe, melder du det tilbake til rammeverket. Det gjør du ikke for valg som bare gjelder dette prosjektet.
