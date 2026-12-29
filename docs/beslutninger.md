# Beslutninger

Én linje per valg som binder andre. Nyeste øverst.

| Dato | Valg | Hvorfor |
|---|---|---|
| 29.12.2026 | Alle commitene i en bunke testes samtidig, i stedet for halvering | Med høyst tre om gangen er det like raskt, enklere, og hver commit på `main` har vært testet |
| 29.12.2026 | Porten kjøres bare på GitHub når noe skal lande, ikke lokalt i køen | Ett svar å stole på, og testene kjører uten tilgang til nøkkelen |
| 29.12.2026 | Dommer og avvisninger er statuser på commiten | Synlige på GitHub, bundet til nøyaktig den koden, og krever ingen database |
| 29.12.2026 | Køen skrives selv | GitHubs merge queue krever pull requests |
| 29.12.2026 | Verktøy og pakker skal være minst sju dager gamle | Vern mot forgiftede pakker |
| 29.12.2026 | Ingen kommentarer eller docstrings i Python | Navn, typer og tester sier det samme og kan sjekkes |
