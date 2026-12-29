import argparse
import shutil
import sys
import tempfile
import time
import tomllib
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from verktoy import svekkelse
from verktoy.skall import Stopp, endrede, git, kjor, trailere, treffer

HER = Path(__file__).parent
SJEKKER = {
    "ruff": ("ruff", "check", "."),
    "format": ("ruff", "format", "--check", "."),
    "typer": ("ty", "check", "verktoy", "tests"),
    "regler": ("ast-grep", "scan", "--error"),
    "dokumenter": (sys.executable, HER / "dokumenter.py"),
    "arbeidsflyter": ("zizmor", "--offline", "-q", ".github/workflows"),
    "hemmeligheter": ("betterleaks", "git", "--no-banner", "--redact", "."),
}


def grensene():
    return tomllib.loads((HER.parent / "rammeverk.toml").read_text())["port"]


def kjor_sjekk(navn, kommando, frist):
    start = time.monotonic()
    try:
        svar = kjor(*kommando, tid=frist, krev=False)
        feil = (svar.stdout + svar.stderr).strip() if svar.returncode else None
        feil = feil if feil != "" else "feilet uten å si hvorfor"
    except FileNotFoundError as unntak:
        feil = str(unntak)
    return navn, time.monotonic() - start, feil


def sjekk():
    frist = grensene()["sjekk_sekunder"]
    with ThreadPoolExecutor() as basseng:
        svar = list(basseng.map(lambda s: kjor_sjekk(*s, frist), SJEKKER.items()))
    for navn, brukt, feil in svar:
        print(f"{'RØD  ' if feil else 'grønn'} {navn} {brukt:.1f} s")
    if rode := [f"## {navn}\n{feil}" for navn, _, feil in svar if feil]:
        raise Stopp("\n\n".join(rode))


def pytest(mappe, filer, frist):
    with tempfile.TemporaryDirectory() as ut:
        rapport = Path(ut) / "junit.xml"
        valg = (f"--junitxml={rapport}", "--continue-on-collection-errors")
        pytest_ = (sys.executable, "-m", "pytest")
        svar = kjor(*pytest_, *valg, *filer, tid=frist, krev=False, mappe=mappe)
        saker = ET.parse(rapport).iter("testcase") if rapport.exists() else []  # noqa: S314
        utfall = {}
        for sak in saker:
            navn = sak.attrib["name"].split("[")[0]
            merker = {barn.tag for barn in sak}
            slag = "feilet" if merker & {"failure", "error"} else "hoppet" if merker else "besto"
            utfall.setdefault(navn, set()).add(slag)
    return svar, utfall


def tester(frist):
    svar, utfall = pytest(None, [], frist)
    if svar.returncode:
        raise Stopp(svar.stdout[-6000:] + svar.stderr[-2000:])
    finnes = set().union(*(svekkelse.testnavn(f.read_text()) for f in Path("tests").rglob("*.py")))
    ikke_kjort = finnes - {navn for navn, slag in utfall.items() if slag == {"besto"}}
    if ikke_kjort:
        raise Stopp(f"Disse testene ble ikke kjørt: {', '.join(sorted(ikke_kjort))}")
    print(f"grønn tester: {len(finnes)} kjørt")


def uten_endringen(base, filer, frist):
    with tempfile.TemporaryDirectory() as ut:
        mappe = Path(ut) / "uten-endringen"
        git("worktree", "add", "-q", "--detach", mappe, base)
        try:
            shutil.copytree("tests", mappe / "tests", dirs_exist_ok=True)
            return pytest(mappe, sorted(filer), frist)[1]
        finally:
            git("worktree", "remove", "--force", mappe)


def uten_bevis(base, krever_test, frist):
    endret = endrede(base, "HEAD")
    if not any(treffer(f, krever_test) for f in endret):
        return []
    gamle, nye = svekkelse.testene(base), svekkelse.testene("HEAD")
    filer = {f: nye[f] for f in endret if nye.get(f)}
    utfall = uten_endringen(base, filer, frist) if filer else {}
    navn = set().union(*filer.values())
    gronne = {n for n in navn if utfall.get(n) == {"besto"}}
    if alltid := gronne - set().union(*gamle.values()):
        return [f"{n} er grønn også uten endringen" for n in sorted(alltid)]
    moduler = {f.removesuffix(".py").replace("/", ".") for f in filer}
    rode = [n for n in navn | moduler if "feilet" in utfall.get(n, ())]
    return [] if rode else ["ingen ny eller endret test er rød uten endringen"]


def port(base):
    grenser = grensene()
    sjekk()
    funn = svekkelse.funn(base, "HEAD", grenser["nye_tester"])
    tester(grenser["test_sekunder"])
    if rod := uten_bevis(base, grenser["krever_test"], grenser["test_sekunder"]):
        funn["rod"] = rod
    meldinger = git("log", "--format=%B%x00", f"{base}..HEAD").split("\0")
    unntak = {u.split(":")[0] for m in meldinger for u in trailere(m.strip(), "Unntak")}
    gjelder = {regel: liste for regel, liste in funn.items() if regel not in unntak}
    stoppet = [f"{regel}: {x}" for regel, liste in gjelder.items() for x in liste]
    if stoppet:
        hjelp = "Rett det, eller skriv «Unntak: <regel>: <grunn>» nederst i commit-meldingen."
        raise Stopp("\n".join([*stoppet, hjelp]))
    print("grønn port")


def main():
    hoved = argparse.ArgumentParser()
    hoved.add_argument("hva", choices=["sjekk", "port"])
    hoved.add_argument("--base")
    args = hoved.parse_args()
    try:
        if args.hva == "sjekk":
            sjekk()
        else:
            port(args.base or git("merge-base", "origin/main", "HEAD"))
    except Stopp as stopp:
        sys.exit(str(stopp))


if __name__ == "__main__":
    main()
