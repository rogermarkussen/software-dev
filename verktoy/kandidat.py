import argparse
import re
import sys

from verktoy import ko, port
from verktoy.github import GitHub
from verktoy.skall import Stopp, git, kjor, trailere, treffer

ARVES = ("Unntak", "Co-Authored-By")


def uten_spor(tekst):
    forste, *resten = tekst.split("\n")
    spor = re.compile(rf"(?:{'|'.join(ko.BYGGERENS + ko.KOENS)})\s*:", re.I)
    return "\n".join([forste, *(linje for linje in resten if not spor.match(linje))])


def pakk(oppgave, bygger, main, hode):
    svar = kjor("git", "merge-tree", "--write-tree", main, hode, krev=False)
    if svar.returncode:
        raise Stopp("Grenen har konflikt med main. Flett inn origin/main, og prøv igjen.")
    commiter = git("rev-list", "--reverse", f"{main}..{hode}").splitlines()
    if not commiter:
        raise Stopp("Grenen har ingen commiter som ikke er på main.")
    alle = [ko.melding(c) for c in commiter]
    arvet = [f"{t}: {v}" for t in ARVES for tekst in alle for v in trailere(tekst, t)]
    nye = [f"Oppgave: {' '.join(oppgave.split())}", f"Bygger: {bygger}"]
    valg = [f"--trailer={linje}" for linje in dict.fromkeys(nye + arvet)]
    tekst = git("interpret-trailers", "--if-exists=addIfDifferent", *valg, inn=uten_spor(alle[0]))
    return git("commit-tree", svar.stdout.splitlines()[0], "-p", main, inn=tekst)


def land(args):
    gren = git("branch", "--show-current")
    if not gren or gren == "main":
        raise Stopp("Lag en egen gren først: git switch -c <navn> origin/main.")
    if git("status", "--porcelain"):
        raise Stopp("Commit først. just land sender det som er committet.")
    main, hode = ko.hent(), git("rev-parse", "HEAD")
    port.port(git("merge-base", main, hode))
    sha = pakk(args.oppgave, args.bygger, main, hode)
    if feil := ko.feil_form(ko.Kandidat(gren, sha)):
        raise Stopp(f"Kandidaten {feil}.")
    git("push", "-q", "origin", f"+{sha}:refs/heads/kandidat/{gren}")
    print(f"Kandidat {gren}: {sha}\nKontroll: just kontroll {gren}\nLanding: just ko")


def finn(navn):
    ko.hent()
    funnet = [k for k in ko.kandidater() if k.navn == navn]
    if not funnet:
        raise Stopp(f"Fant ikke kandidaten {navn}. Se just kandidater.")
    return funnet[0]


def kontroll(args):
    k = finn(args.navn)
    tekst = ko.melding(k.sha)
    unntak = trailere(tekst, "Unntak") or ["ingen"]
    print(f"# Kandidat {k.sha}\n\nOppgave: {trailere(tekst, 'Oppgave')[0]}")
    print("Unntak byggeren ber om: " + "; ".join(unntak))
    kritiske = [f for f in ko.filene(k.sha) if treffer(f, ko.oppsett()["kritisk"])]
    print("Kritiske filer som endres: " + (", ".join(kritiske) or "ingen"))
    print(f"\n```diff\n{git('diff', f'{k.sha}^', k.sha)}\n```")


def dom(args):
    tekst = sys.stdin.read().strip()
    if not tekst:
        raise Stopp("Skriv dommen på stdin. Første linje er konklusjonen.")
    GitHub().dom(args.sha, args.modell.lower(), args.dom == "godkjent", tekst)
    print(f"{args.dom.upper()} {args.sha[:7]}")


def vis(_):
    ko.hent()
    regler, tjeneste = ko.oppsett(), GitHub()
    for k in ko.kandidater():
        feil = ko.feil_form(k)
        print(k.navn, k.sha[:7], feil or ko.kontroll(k, regler, tjeneste.dommer(k.sha)))


def les_argumenter():
    hoved = argparse.ArgumentParser()
    under = hoved.add_subparsers(required=True)
    p = under.add_parser("land")
    p.add_argument("oppgave")
    p.add_argument("bygger")
    p.set_defaults(gjor=land)
    p = under.add_parser("kontroll")
    p.add_argument("navn")
    p.set_defaults(gjor=kontroll)
    p = under.add_parser("dom")
    p.add_argument("sha")
    p.add_argument("dom", choices=["godkjent", "avvist"])
    p.add_argument("modell")
    p.set_defaults(gjor=dom)
    under.add_parser("vis").set_defaults(gjor=vis)
    return hoved.parse_args()


def main():
    args = les_argumenter()
    try:
        args.gjor(args)
    except Stopp as stopp:
        sys.exit(str(stopp))


if __name__ == "__main__":
    main()
