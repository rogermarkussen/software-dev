# Kjernen

Lik for alle prosjekter. Her står det ingenting om språk, verktøy eller plattform.

## De to sporene

Mennesket finner ut hva det vil ha i prøvesporet. Agentene bygger det ordentlig i produktsporet. Begge går samtidig, og ingen av dem venter på den andre.

| | Prøvesporet | Produktsporet |
|---|---|---|
| Formål | Se og kjenne på en idé | Noe som tåler bruk |
| Tempo | En endring om gangen, så raskt som mulig | Så raskt som sperrene tillater |
| Krav | Det starter, og det går an å prøve | Hele flyten under |
| Tester og kontroll | Ingen | Alltid |
| Hvor | Egen kopi med egne data, aldri på `main` | Egen gren per kort, lander på `main` |

**I prøvesporet** gjør agenten det mennesket ber om, viser det og venter på neste ønske. Den spør ikke om lov og foreslår ikke tester. Stopplista gjelder også her. Hver endring lagres som en egen versjon, så det går an å gå tilbake, og får én linje i prøveloggen: ønsket, hva som ble gjort, hva mennesket sa, og hva som ble bestemt. Det som ble forkastet, står der også, med grunnen.

**«Vi går for dette»**, «lag kort» eller «putt det i appen» starter overgangen. Agenten gjør resten uten flere spørsmål:

1. Les prøveloggen, og del det som er bestemt, i små kort. Bare det mennesket har sagt ja til, blir med.
2. Hvert kort sier hva som skal være sant, hva som ble valgt og forkastet, hvilken versjon av prøven som er fasit, hva som beviser det, og hvilke kort det venter på.
3. Kort som ikke er avhengige av hverandre eller endrer det samme, bygges samtidig. Resten tas i tur og orden.
4. Bygg det på nytt i produktet. Prøven er fasit for hvordan det ser ut og oppfører seg, ikke for koden.
5. Når kortene har landet, får mennesket den nye versjonen, og prøvesporet oppdateres fra `main`. Det som fortsatt prøves ut, beholdes.

Mennesket kan fortsette i prøvesporet hele tiden.

## Flyten i produktsporet

| Steg | Inn | Ut |
|---|---|---|
| Mål | Det mennesket vil | Prioriterte mål med grenser |
| Kort | Det som er valgt i prøvesporet, eller et mål som ikke er nådd | Én endring, og hva som viser at den er ferdig |
| Bygg | Kortet | En endring på en egen gren |
| Bevis | Endringen | Et resultat som ville vært annerledes uten den |
| Kontroll | Kortet, endringen og beviset | Godkjent, eller avvist med en feil som kan gjenskapes |
| Landing | Det som er godkjent | Nøyaktig det som ble prøvd, på `main` |
| Spor | Alt som gikk tregt eller galt underveis | Hendelser den ytre loopen kan lære av |

## Kravene

De gjelder produktsporet.

1. **Den som bygger, godkjenner ikke.** Kontrolløren får oppgaven og endringen, ikke byggerens forklaring, og er helst en annen modell.
2. **Det som lander, er det som ble prøvd.** Endres det etterpå, prøves det på nytt.
3. **Manglende svar er ikke grønt.** Det er heller ikke rødt. Finn ut hvorfor svaret mangler.
4. **Ingen svekker sin egen sperre.** En endring i sjekker, bevis eller landing vurderes med reglene slik de var før.
5. **Umulig foran sjekk, sjekk foran tekst.** Skriv en regel i en instruks bare når den ikke kan håndheves.
6. **Feil fanges så tidlig som mulig.** Det sjekken kan ta, skal ikke vente på beviset, og det beviset kan ta, skal ikke vente på kontrollen.
7. **Samme feil to ganger endrer oppsettet.** Å rette feilen er ikke nok.

## Den indre loopen: løser oppgaver

En agent som jobber alene, gjentar dette:

1. Ta den øverste oppgaven som ikke er blokkert. Er køen tom, finner den gapet mellom målene og tallene og foreslår oppgaver.
2. Gjennomfør flyten. Agenter som jobber samtidig, har hver sin arbeidskopi og hver sin oppgave.
3. Skriv resultatet der neste agent finner det. Ingenting viktig finnes bare i en samtale.

**Den stopper oppgaven og spør når:**

- den treffer stopplista, eller noe som ikke kan gjøres om
- samme oppgave er avvist to ganger, og en annen løsning eller et smalere kort også er avvist
- taket på tid eller kostnad er nådd
- målene er i strid med hverandre

Spørsmålet skal ha et forslag og det som trengs for å svare. Mens den venter, tar den neste oppgave. Spørsmål samles, så mennesket slipper å svare på ett og ett. Den stopper helt når `main` er rød eller en sperre ikke virker.

## Den ytre loopen: forbedrer måten vi jobber på

Den går så lenge prosjektet lever. Den indre loopen endrer produktet, den ytre endrer oppsettet: sjekker, bevis, verktøy, skills, instrukser og flyt.

**Spor samles hele tiden.** Hver hendelse får én linje: oppgaven, hva som skjedde, hva det kostet og den antatte årsaken. Kommandoene skriver det de ser selv, og agenten skriver resten når det skjer. Sporene ligger utenfor grenen, så avviste forsøk også er med.

| Hendelse | Spørsmålet den reiser |
|---|---|
| En feil landet | Hvilken sperre skulle tatt den? |
| Kandidaten ble avvist | Kunne en sjekk sagt det før? |
| Noe måtte gjøres på nytt | Hva manglet agenten da den begynte? |
| Feil verktøy eller omvei | Hvorfor var det riktige vanskeligere å finne? |
| Et menneske måtte hjelpe eller si ja underveis | Hva må til for at agenten klarer det selv neste gang? |
| Produktet ble annerledes enn prøven | Hva manglet på kortet? |
| En sperre stoppet noe riktig | Er sperren for streng eller upresis? |

**Runden går etter hver tiende oppgave, og straks når en alvorlig feil har landet.** Noe annet enn agentens hukommelse starter den. En agent som ikke bygde oppgavene, gjør dette:

1. **Se om forrige forbedring virket.** Gjorde den ikke det, tas den ut igjen.
2. **Finn mønsteret som koster mest.** Én hendelse er nok når skaden er stor, ellers trengs to.
3. **Finn årsaken i oppsettet**, ikke hos agenten. «Være mer nøye» er ikke et tiltak.
4. **Velg det sterkeste tiltaket som er mulig:** fjern årsaken, gjør feilen umulig, lag en sjekk, gjør riktig verktøy til det enkleste valget, og skriv tekst først når ingenting annet går.
5. **Vis at det virker.** Spill av den gamle hendelsen: den skal gå annerledes nå. Skriv hvilket tall som skal endre seg.
6. **Land det gjennom den vanlige flyten**, én forbedring om gangen.

**Runden skal også rydde.** Tekst som ikke lenger endrer noe, slettes. En sperre fjernes bare når en plantet feil viser at en annen tar det samme.

**Den kan ikke gjøre det lettere for seg selv.** Mål, grenser, stoppliste og autonominivå kan den bare foreslå å endre. Færre hendelser fordi færre blir skrevet ned, er ikke en forbedring.

**Det som gjelder flere prosjekter, sendes til rammeverket** som et forslag med hendelsene som bevis. Slik starter neste prosjekt med det forrige har lært.

## Autonomi

| Nivå | Mennesket godkjenner | Går videre når |
|---|---|---|
| 1 | Hva som går fra prøvesporet til produktet | 20 landinger på rad uten en feil som måtte rettes etterpå |
| 2 | Kort som er kritiske eller endrer retningen. Resten lager agenten selv | 20 nye landinger på rad uten en slik feil |
| 3 | Mål og det som ikke kan gjøres om | Øverste nivå |

Et kort er godkjent når mennesket har sagt ja til det. Landingen spør aldri på nytt. Et prosjekt starter på nivå 1. Mennesket hever nivået, aldri agenten. En alvorlig feil som har landet, senker det ett nivå til feilen er blitt en sjekk.
