import contextlib
import fcntl
import sys
import tomllib
from dataclasses import dataclass
from itertools import takewhile

from verktoy.github import GitHub
from verktoy.skall import Stopp, Utfall, fellesmappe, git, kjor, trailere, treffer

MAIN = "refs/ko/main"
KANDIDATER = "refs/ko/kandidat/"
KRAV = {"lett": 0, "vanlig": 1, "kritisk": 2}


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


def oppsett():
    return tomllib.loads(git("show", f"{MAIN}:rammeverk.toml"))


def kandidater():
    linjer = git(
        "for-each-ref", "--sort=committerdate", "--format=%(objectname) %(refname)", KANDIDATER
    )
    delt = (linje.split(" ", 1) for linje in linjer.splitlines())
    return [Kandidat(ref.removeprefix(KANDIDATER), sha) for sha, ref in delt]


def melding(sha):
    return git("log", "-1", "--format=%B", sha)


def familie(modell):
    return modell.split("-")[0].lower()


def filene(sha):
    liste = git("diff-tree", "-r", "--no-commit-id", "--name-only", "-z", sha)
    return liste.strip("\0").split("\0")


def feil_form(kandidat):
    if git("rev-list", "--count", f"{MAIN}..{kandidat.sha}") != "1":
        return "må være én commit oppå main, lag den med just land"
    mangler = [t for t in ("Oppgave", "Bygger") if not trailere(melding(kandidat.sha), t)]
    return f"mangler {' og '.join(mangler)} i meldingen" if mangler else None


def kontroll(kandidat, regler, dommer):
    if not all(dommer.values()):
        return "avvist"
    if all(treffer(f, regler["uten_kontroll"]) for f in filene(kandidat.sha)):
        return "klar"
    bygger = familie(trailere(melding(kandidat.sha), "Bygger")[0])
    return "klar" if len(dommer.keys() - {bygger}) >= KRAV[regler["risiko"]] else "venter"


def neste_bunke(klare, regler):
    if not klare:
        return []
    kritisk = [any(treffer(f, regler["kritisk"]) for f in filene(k.sha)) for k in klare]
    if kritisk[0]:
        return klare[:1]
    vanlige = takewhile(lambda par: not par[1], zip(klare, kritisk, strict=True))
    return [k for k, _ in vanlige][: regler["ko"]["bunke"]]


def legg_pa(tipp, sha, dommere):
    svar = kjor("git", "merge-tree", "--write-tree", f"--merge-base={sha}^", tipp, sha, krev=False)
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


def samme_innhold(a, b):
    return git("rev-parse", f"{a}^{{tree}}") == git("rev-parse", f"{b}^{{tree}}")


class Ko:
    def __init__(self, tjeneste, ut=print):
        self.tjeneste = tjeneste
        self.ut = ut

    def kjor(self):
        with self.las():
            forrige = []
            while klare := self.runde():
                if klare == forrige:
                    raise Stopp(f"Køen kommer ikke videre med {klare[0].navn}.")
                forrige = klare

    @contextlib.contextmanager
    def las(self):
        with (fellesmappe() / "ko.las").open("w") as fil:
            try:
                fcntl.flock(fil, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Stopp("Køen kjører alt i en annen prosess.") from None
            yield

    def runde(self):
        hent()
        regler = oppsett()
        dommer, klare = self.sorter(regler)
        bunke = neste_bunke(klare, regler)
        kjede = self.sett_sammen(bunke, dommer)
        if kjede:
            self.prov_og_land(kjede, regler["ko"]["vent_sekunder"])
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
            alene = legg_pa(base, k.sha, dommer[k])
            if alene is None:
                self.avvis(k, "konflikt med main")
            elif samme_innhold(alene, base):
                self.slett(k)
                self.ut(f"FERDIG   {k.navn}: innholdet er alt på main")
            elif (ny := legg_pa(tipp, k.sha, dommer[k])) and not samme_innhold(ny, tipp):
                kjede.append(Ledd(k, ny))
        return kjede

    def prov_og_land(self, kjede, vent):
        grener = [f"refs/heads/ko/{ledd.sha}" for ledd in kjede]
        par = zip(kjede, grener, strict=True)
        git("push", "-q", "origin", *[f"{ledd.sha}:{g}" for ledd, g in par])
        try:
            utfall = self.tjeneste.vent([ledd.sha for ledd in kjede], vent)
            gronne = list(takewhile(lambda ledd: utfall[ledd.sha] is Utfall.GRONN, kjede))
            if gronne:
                self.tjeneste.flytt_main(gronne[-1].sha)
                for ledd in gronne:
                    self.slett(ledd.kandidat)
                    self.ut(f"LANDET   {ledd.kandidat.navn}: {ledd.sha[:7]}")
        finally:
            kjor("git", "push", "-q", "origin", *[f":{g}" for g in grener], krev=False)
        if len(gronne) == len(kjede):
            return
        stoppet = kjede[len(gronne)]
        if utfall[stoppet.sha] is Utfall.UAVKLART:
            raise Stopp(f"Porten ga ikke svar for {stoppet.kandidat.navn}. Ingenting er avvist.")
        self.avvis(stoppet.kandidat, f"porten er rød på {stoppet.sha[:7]}", stoppet.sha)

    def slett(self, k):
        ref = f"refs/heads/kandidat/{k.navn}"
        las = f"--force-with-lease={ref}:{k.sha}"
        kjor("git", "push", "-q", las, "origin", f":{ref}", krev=False)

    def avvis(self, k, grunn, provd=None):
        gammel = f"refs/heads/kandidat/{k.navn}"
        ny = f"refs/heads/avvist/{k.navn}-{k.sha[:7]}"
        git(
            "push",
            "-q",
            "--atomic",
            f"--force-with-lease={gammel}:{k.sha}",
            "origin",
            f"+{k.sha}:{ny}",
            f":{gammel}",
        )
        self.tjeneste.si_fra(k.sha, grunn, provd)
        self.ut(f"AVVIST   {k.navn}: {grunn}")


def main():
    try:
        Ko(GitHub()).kjor()
    except Stopp as stopp:
        sys.exit(str(stopp))


if __name__ == "__main__":
    main()
