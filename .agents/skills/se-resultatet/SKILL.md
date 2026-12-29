---
name: se-resultatet
description: Slik kjører du køen, porten og låsen i dette repoet og ser at de virker, lokalt og på GitHub.
---

# Se at det virker

- **Køen lokalt:** `just test tests/test_ko.py`. Testene bygger et ekte git-repo med en egen fjernkopi, så du ser grenene flytte seg. Bruk `Prove` og `nytt_verksted` i `tests/conftest.py` når du vil prøve et nytt tilfelle.
- **Porten lokalt:** `just port`. Den skriver tiden for hver sjekk.
- **Porten på GitHub:** `gh run list --workflow port.yml`, og `gh run view <id> --log-failed` når den er rød.
- **Hvorfor en kandidat ble avvist:** `gh api repos/{owner}/{repo}/commits/<sha>/status`.
- **Låsen:** `just las-prov` prøver to veier forbi og skriver svaret fra GitHub. Begge skal være avvist. Kjør den bare når Roger ber om det.

Endrer du en sjekk, viser du at den virker: plant feilen den skal fange, og se at den blir rød.
