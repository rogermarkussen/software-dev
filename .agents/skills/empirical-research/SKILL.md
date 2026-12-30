---
name: empirical-research
description: Bruk når en idé er ny, når to løsninger står mot hverandre, eller når noen påstår at noe er raskere, tryggere eller nødvendig. Avgjør det med primærkilder og et forsøk.
---

# Empirisk undersøkelse

Svaret skal være noe du har sett, ikke noe du har resonnert deg fram til.

1. **Skriv påstanden** og hva som ville motbevise den, på to linjer.
2. **Se om det alt er avgjort** i `docs/beslutninger.md`, i en test eller i en av skillene `design-principles` og `project-goals`. Da stopper du der.
3. **Gå til primærkilden:** koden, den offisielle dokumentasjonen for versjonen vi bruker, eller registeret pakken kommer fra. Skriv adresse og dato. Verktøy for agenter endrer seg på uker, så det som er eldre enn to måneder, merkes som gammelt.
4. **Lag det minste forsøket som kan motbevise ideen.** Mål fart ved å veksle mellom gammel og ny (A, B, B, A) på samme maskin. Vis oppførsel med en test som er rød uten endringen.
5. **Konkluder på høyst seks linjer:** gjør det, la være eller undersøk mer, tallene, prinsippet eller målet som avgjør, og hva det koster.

## Regler

- Faktaspørsmål sendes ikke til mennesket. De måles. Det som gjelder mål, smak og prioritering, spør du om.
- Let etter bevis mot ideen. Ett motbevis veier mer enn mange eksempler som passer.
- Det du ikke fikk målt, merker du «ikke bekreftet».
- Forsøket gjøres på en egen gren eller i en midlertidig mappe, og lander aldri selv.
- Endrer funnet et prinsipp eller et mål, foreslår du én linje.
