import argparse
import os
import sys
from pathlib import Path

from verktoy import ko
from verktoy.github import ACTIONS, JOBB, GitHub
from verktoy.skall import Stopp, git, kjor

HVEM = "ko: bare køen skriver til main"
VILKAR = "ko: main er alltid grønn og lineær"


def regelsett(navn, regler, forbi):
    return {
        "name": navn,
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["refs/heads/main"], "exclude": []}},
        "bypass_actors": forbi,
        "rules": regler,
    }


def regelsettene():
    sjekken = {
        "strict_required_status_checks_policy": False,
        "do_not_enforce_on_create": False,
        "required_status_checks": [{"context": JOBB, "integration_id": ACTIONS}],
    }
    koen = [{"actor_id": None, "actor_type": "DeployKey", "bypass_mode": "always"}]
    vilkar = [
        {"type": "deletion"},
        {"type": "non_fast_forward"},
        {"type": "required_linear_history"},
        {"type": "required_status_checks", "parameters": sjekken},
    ]
    return [regelsett(HVEM, [{"type": "update"}], koen), regelsett(VILKAR, vilkar, [])]


def lag_nokkel(repo):
    mappe = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "ko"
    mappe.mkdir(mode=0o700, parents=True, exist_ok=True)
    fil = mappe / repo.replace("/", "-")
    if not fil.exists():
        kjor("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", f"ko {repo}", "-f", fil)
    vertsnokler = kjor("gh", "api", "meta", "--jq", ".ssh_keys[]").stdout.splitlines()
    linjer = "".join(f"github.com {n}\n" for n in vertsnokler)
    Path(f"{fil}.known_hosts").write_text(linjer)
    git("config", "ko.nokkel", fil)
    return Path(f"{fil}.pub").read_text().strip()


def sett_opp(hub):
    offentlig = lag_nokkel(hub.repo)
    skriver = [n for n in hub.api("/keys") if not n["read_only"]]
    andre = [n["title"] for n in skriver if not offentlig.startswith(n["key"])]
    if andre:
        raise Stopp(f"Regelsettet slipper forbi alle nøkler som kan skrive. Fjern: {andre}")
    if not skriver:
        hub.api("/keys", inn={"title": "ko", "key": offentlig, "read_only": False})
    finnes = {r["name"]: r["id"] for r in hub.api("/rulesets")}
    for sett in regelsettene():
        nummer = finnes.get(sett["name"])
        sti, metode = (f"/rulesets/{nummer}", "PUT") if nummer else ("/rulesets", "POST")
        hub.api(sti, "-X", metode, inn=sett)
    print("Låsen er satt opp. Prøv den med just las-prov.")


def prov(hub):
    ko.hent()
    tom = git("commit-tree", f"{ko.MAIN}^{{tree}}", "-p", ko.MAIN, "-m", "Prøve av låsen")
    svar = kjor("git", "push", "origin", f"{tom}:refs/heads/main", krev=False)
    rapporter("Vanlig innlogging, rett til main", svar.returncode, svar.stderr)
    try:
        hub.flytt_main(tom, pauser=(0,))
        kode, tekst = 0, ""
    except Stopp as stopp:
        kode, tekst = 1, str(stopp)
    rapporter("Nøkkelen til køen, uten grønn port", kode, tekst)


def rapporter(hva, kode, tekst):
    grunner = [x.strip() for x in tekst.splitlines() if "remote: -" in x or "GH013" in x]
    print(f"{hva}: {'AVVIST' if kode else 'SLAPP GJENNOM'}", *grunner, sep="\n  ")
    if not kode:
        raise Stopp("Låsen holder ikke. main har fått en tom commit.")


def main():
    hoved = argparse.ArgumentParser()
    hoved.add_argument("hva", choices=["opp", "prov"])
    args = hoved.parse_args()
    try:
        (sett_opp if args.hva == "opp" else prov)(GitHub())
    except Stopp as stopp:
        sys.exit(str(stopp))


if __name__ == "__main__":
    main()
