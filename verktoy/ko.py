import contextlib
import fcntl
import os
import sys
import tomllib
from dataclasses import dataclass
from itertools import takewhile

from verktoy.github import GitHub
from verktoy.skall import (
    Stopp,
    Utfall,
    endrede,
    fellesmappe,
    git,
    kjor,
    linjene,
    trailere,
    treffer,
)

MAIN = "refs/ko/main"
KANDIDATER = "refs/ko/kandidat/"
BYGGERENS = ("Oppgave", "Bygger")
KOENS = ("Kontrollert-av", "Kandidat")
FAMILIER = ("claude", "gemini", "gpt", "grok")
KRAV = {"lett": 0, "vanlig": 1, "kritisk": 2}
PROVD = "refs/ko/provd/"


@dataclass(frozen=True)
class Kandidat:
    navn: str
    sha: str


@dataclass(frozen=True)
class Ledd:
    kandidat: Kandidat
    sha: str


def hent():
    git(
        "fetch",
        "-q",
        "--prune",
        "origin",
        "+refs/heads/main:refs/ko/main",
        "+refs/heads/kandidat/*:refs/ko/kandidat/*",
    )
    return git("rev-parse", MAIN)


def oppsett():
    return tomllib.loads(git("show", f"{MAIN}:rammeverk.toml"))


def kandidater():
    linjer = git(
        "for-each-ref", "--sort=committerdate", "--format=%(objectname) %(refname)", KANDIDATER
    )
    delt = (linje.split(" ", 1) for linje in linjene(linjer))
    return [Kandidat(ref.removeprefix(KANDIDATER), sha) for sha, ref in delt]


def melding(sha):
    return git("log", "-1", "--format=%B", sha)


def familie(modell):
    return modell.split("-")[0].lower()


def filene(sha):
    return endrede(f"{sha}^", sha)


def feil_form(kandidat):
    foreldre = git("log", "-1", "--format=%P", kandidat.sha).split()
    nye = git("rev-list", "--count", f"{MAIN}..{kandidat.sha}")
    if len(foreldre) != 1 or nye != "1":
        return "må være én commit oppå main, lag den med just land"
    tekst = melding(kandidat.sha)
    if any(len(verdier := trailere(tekst, t)) != 1 or not verdier[0] for t in BYGGERENS):
        return f"må ha nøyaktig én {' og én '.join(BYGGERENS)} i meldingen"
    if familie(trailere(tekst, "Bygger")[0]) not in FAMILIER:
        return f"må ha en Bygger i meldingen som begynner med {', '.join(FAMILIER)}"
    if any(trailere(tekst, t) for t in KOENS):
        return f"kan ikke ha {' eller '.join(KOENS)} i meldingen, det skriver køen"
    return None


def kontroll(kandidat, regler, dommer):
    if not all(dommer.values()):
        return "avvist"
    if all(treffer(f, regler["uten_kontroll"]) for f in filene(kandidat.sha)):
        return "klar"
    bygger = familie(trailere(melding(kandidat.sha), "Bygger")[0])
    andre = {familie(modell) for modell in dommer} - {bygger}
    return "klar" if len(andre) >= KRAV[regler["risiko"]] else "venter"


def neste_bunke(klare, regler):
    if not klare:
        return []
    kritisk = [any(treffer(f, regler["kritisk"]) for f in filene(k.sha)) for k in klare]
    if kritisk[0]:
        return klare[:1]
    vanlige = takewhile(lambda par: not par[1], zip(klare, kritisk, strict=True))
    return [k for k, _ in vanlige][: regler["ko"]["bunke"]]


def legg_pa(tipp, sha, dommere):
    valg = ("--write-tree", "-Xno-renames", f"--merge-base={sha}^")
    svar = kjor("git", "merge-tree", *valg, tipp, sha, krev=False)
    if svar.returncode == 1:
        return None
    if svar.returncode:
        raise Stopp(svar.stderr)
    linjer = [f"Kontrollert-av: {d}" for d in sorted(dommere)] + [f"Kandidat: {sha}"]
    tekst = git("interpret-trailers", *[f"--trailer={x}" for x in linjer], inn=melding(sha))
    navn, epost, dato = git("log", "-1", "--format=%an%n%ae%n%aI", sha).splitlines()
    forfatter = {"GIT_AUTHOR_NAME": navn, "GIT_AUTHOR_EMAIL": epost, "GIT_AUTHOR_DATE": dato}
    tre = svar.stdout.splitlines()[0]
    return git("commit-tree", tre, "-p", tipp, inn=tekst, miljo=forfatter)


def husk(tipp, sha, dommere):
    ref = f"{PROVD}{sha}/{tipp}"
    if kjent := git("rev-parse", "-q", "--verify", ref, krev=False):
        return kjent
    if ny := legg_pa(tipp, sha, dommere):
        git("update-ref", ref, ny)
    return ny


def glem(sha):
    for ref in git("for-each-ref", "--format=%(refname)", f"{PROVD}{sha}/").splitlines():
        git("update-ref", "-d", ref)


def samme_innhold(a, b):
    return git("rev-parse", f"{a}^{{tree}}") == git("rev-parse", f"{b}^{{tree}}")


def koden():
    return git("ls-tree", MAIN, "verktoy", "justfile")


class Ko:
    def __init__(self, tjeneste, ut=print):
        self.tjeneste = tjeneste
        self.ut = ut

    def kjor(self):
        with self.las():
            try:
                return self.alle_rundene()
            finally:
                self.rydd()

    def alle_rundene(self):
        hent()
        startet_med, forrige = koden(), []
        while klare := self.runde():
            hent()
            if koden() != startet_med:
                return True
            if klare == forrige:
                raise Stopp(f"Køen kommer ikke videre med {klare[0].navn}.")
            forrige = klare
        return False

    @contextlib.contextmanager
    def las(self):
        with (fellesmappe() / "ko.las").open("w") as fil:
            try:
                fcntl.flock(fil, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Stopp("Køen kjører alt i en annen prosess.") from None
            yield

    def runde(self):
        regler = oppsett()
        dommer, klare = self.sorter(regler)
        bunke = neste_bunke(klare, regler)
        kjede = self.sett_sammen(bunke, dommer)
        if kjede:
            self.prov_og_land(kjede, regler)
        return klare

    def sorter(self, regler):
        dommer, klare = {}, []
        for k in kandidater():
            if feil := feil_form(k):
                self.avvis(k, feil)
                continue
            dommer[k] = self.tjeneste.dommer(k.sha)
            tilstand = kontroll(k, regler, dommer[k])
            if tilstand == "klar":
                klare.append(k)
            elif tilstand == "avvist":
                self.avvis(k, "avvist i kontrollen")
            else:
                self.ut(f"VENTER   {k.navn}: mangler kontroll av {k.sha[:7]}")
        return dommer, klare

    def sett_sammen(self, bunke, dommer):
        base = git("rev-parse", MAIN)
        kjede = []
        for k in bunke:
            tipp = kjede[-1].sha if kjede else base
            alene = husk(base, k.sha, dommer[k])
            if alene is None:
                self.avvis(k, "konflikt med main")
            elif samme_innhold(alene, base):
                self.slett(k)
                self.ut(f"FERDIG   {k.navn}: innholdet er alt på main")
            elif (ny := husk(tipp, k.sha, dommer[k])) and not samme_innhold(ny, tipp):
                kjede.append(Ledd(k, ny))
        return kjede

    def prov_og_land(self, kjede, regler):
        shaer = [ledd.sha for ledd in kjede]
        ukjente = [sha for sha in shaer if self.tjeneste.utfall(sha) is Utfall.UAVKLART]
        if ukjente:
            git("push", "-q", "origin", *[f"{sha}:refs/heads/ko/{sha}" for sha in ukjente])
        utfall = self.tjeneste.vent(shaer, regler["ko"]["vent_sekunder"])
        hent()
        gjelder = list(takewhile(lambda ledd: self.fortsatt_klar(ledd.kandidat, regler), kjede))
        gronne = list(takewhile(lambda ledd: utfall[ledd.sha] is Utfall.GRONN, gjelder))
        if gronne:
            self.tjeneste.flytt_main(gronne[-1].sha)
        for ledd in gronne:
            self.slett(ledd.kandidat)
            self.ut(f"LANDET   {ledd.kandidat.navn}: {ledd.sha[:7]}")
        if gronne == gjelder:
            return
        stoppet = gjelder[len(gronne)]
        if utfall[stoppet.sha] is Utfall.UAVKLART:
            raise Stopp(f"Porten ga ikke svar for {stoppet.kandidat.navn}. Den er ikke avvist.")
        self.avvis(stoppet.kandidat, f"porten er rød på {stoppet.sha[:7]}", stoppet.sha)

    def fortsatt_klar(self, k, regler):
        return k in kandidater() and kontroll(k, regler, self.tjeneste.dommer(k.sha)) == "klar"

    def rydd(self):
        svar = kjor("git", "ls-remote", "origin", "refs/heads/ko/*", krev=False)
        par = [linje.split("\t") for linje in svar.stdout.splitlines()]
        for sha, ref in (p for p in par if p[1] == f"refs/heads/ko/{p[0]}"):
            kjor(
                "git",
                "push",
                "-q",
                f"--force-with-lease={ref}:{sha}",
                "origin",
                f":{ref}",
                krev=False,
            )

    def slett(self, k):
        ref = f"refs/heads/kandidat/{k.navn}"
        las = f"--force-with-lease={ref}:{k.sha}"
        kjor("git", "push", "-q", las, "origin", f":{ref}", krev=False)
        glem(k.sha)

    def avvis(self, k, grunn, provd=None):
        gammel = f"refs/heads/kandidat/{k.navn}"
        ny = f"refs/heads/avvist/{k.navn}-{k.sha[:7]}"
        self.tjeneste.si_fra(k.sha, grunn, provd)
        git(
            "push",
            "-q",
            "--atomic",
            f"--force-with-lease={gammel}:{k.sha}",
            "origin",
            f"+{k.sha}:{ny}",
            f":{gammel}",
        )
        glem(k.sha)
        self.ut(f"AVVIST   {k.navn}: {grunn}")


def main():
    try:
        if Ko(GitHub()).kjor():
            print("Køen har landet ny kode for seg selv og starter på nytt.")
            sys.exit(os.EX_TEMPFAIL)
    except Stopp as stopp:
        sys.exit(str(stopp))


if __name__ == "__main__":
    main()
