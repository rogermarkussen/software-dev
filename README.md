<img src="assets/icon.svg" width="64" height="64" alt="">

# software-dev

Et rammeverk som starter nye prosjekter for kodeagenter med prinsipper, sjekker, skills og landing på plass fra første dag. Det er laget til eget bruk og er under arbeid.

**Trinn 1 er kjernen:** en kø som lander på `main` uten pull requests, en port som tester nøyaktig den commiten som skal lande, og fem korte skills. Oppsettsguiden kommer i trinn 2.

- [Slik virker landingen](docs/landing.md)
- [Beslutningene](docs/beslutninger.md)
- [Reglene for agentene](AGENTS.md)

## Kom i gang

Du trenger [mise](https://mise.jdx.dev), `git` og `gh`.

```
mise install
mise exec -- just sjekk
mise exec -- just test
```

Ideene bygger på det [Lauren Tan](https://x.com/poteto/status/2137749795133354178) har delt om å flytte kontrollen tidlig og la kode håndheve reglene.
