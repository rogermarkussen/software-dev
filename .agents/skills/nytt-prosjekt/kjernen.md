# Kjernen

Lik for alle prosjekter. Her står det ingenting om språk, verktøy eller plattform.

## Flyten

| Steg | Inn | Ut |
|---|---|---|
| Mål | Det mennesket vil | Prioriterte mål med grenser |
| Oppgave | Et mål som ikke er nådd | Én endring, og hva som viser at den er ferdig |
| Bygg | Oppgaven | En endring på en egen gren |
| Bevis | Endringen | Et resultat som ville vært annerledes uten den |
| Kontroll | Oppgaven, endringen og beviset | Godkjent, eller avvist med en feil som kan gjenskapes |
| Landing | Det som er godkjent | Nøyaktig det som ble prøvd, på `main` |
| Spor | Alt som gikk tregt eller galt underveis | Hendelser den ytre loopen kan lære av |

## Kravene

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
- samme oppgave er avvist to ganger
- taket på tid eller kostnad er nådd
- målene er i strid med hverandre

Spørsmålet skal ha et forslag og det som trengs for å svare. Mens den venter, tar den neste oppgave. Den stopper helt når `main` er rød eller en sperre ikke virker.

## Den ytre loopen: forbedrer måten vi jobber på

Den går så lenge prosjektet lever. Den indre loopen endrer produktet, den ytre endrer oppsettet: sjekker, bevis, verktøy, skills, instrukser og flyt.

**Spor samles hele tiden.** Hver hendelse får én linje: oppgaven, hva som skjedde, hva det kostet og den antatte årsaken. Kommandoene skriver det de ser selv, og agenten skriver resten når det skjer. Sporene ligger utenfor grenen, så avviste forsøk også er med.

| Hendelse | Spørsmålet den reiser |
|---|---|
| En feil landet | Hvilken sperre skulle tatt den? |
| Kandidaten ble avvist | Kunne en sjekk sagt det før? |
| Noe måtte gjøres på nytt | Hva manglet agenten da den begynte? |
| Feil verktøy eller omvei | Hvorfor var det riktige vanskeligere å finne? |
| Et menneske måtte hjelpe | Hva må til for at agenten klarer det selv neste gang? |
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
| 1 | Hver landing | Sperrene er prøvd, og 10 landinger på rad er godkjent uten endring |
| 2 | Det kritiske og det på stopplista | 20 landinger på rad uten en feil som måtte rettes etterpå |
| 3 | Mål og det som ikke kan gjøres om | Øverste nivå |

Et prosjekt starter på nivå 1. Mennesket hever nivået, aldri agenten. En alvorlig feil som har landet, senker det ett nivå til feilen er blitt en sjekk.
