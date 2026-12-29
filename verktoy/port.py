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
from verktoy.skall import Stopp, git, kjor, trailere

PY = (sys.executable, "-m")
SJEKKER = {
    "ruff": ("ruff", "check", "."),
    "format": ("ruff", "format", "--check", "."),
    "typer": ("ty", "check", "verktoy", "tests"),
    "regler": ("ast-grep", "scan", "--error"),
    "dokumenter": (*PY, "verktoy.dokumenter"),
    "arbeidsflyter": ("zizmor", "--offline", "-q", ".github/workflows"),
    "hemmeligheter": ("betterleaks", "git", "--no-banner", "--redact", "."),
}


def tid():
    return tomllib.loads(Path("rammeverk.toml").read_text())["port"]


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
    frist = tid()["sjekk_sekunder"]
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
        svar = kjor(*PY, "pytest", *valg, *filer, tid=frist, krev=False, mappe=mappe)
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


def alltid_gronne(base, frist):
    gamle, nye = svekkelse.testene(base), svekkelse.testene("HEAD")
    nye_tester = {f: navn - gamle.get(f, set()) for f, navn in nye.items()}
    nye_tester = {f: navn for f, navn in nye_tester.items() if navn}
    endret = git("diff", "--name-only", base, "HEAD").splitlines()
    if not nye_tester or all(f.startswith("tests/") for f in endret):
        return []
    with tempfile.TemporaryDirectory() as ut:
        mappe = Path(ut) / "uten-endringen"
        git("worktree", "add", "-q", "--detach", mappe, base)
        try:
            shutil.copytree("tests", mappe / "tests", dirs_exist_ok=True)
            _, utfall = pytest(mappe, sorted(nye_tester), frist)
        finally:
            git("worktree", "remove", "--force", mappe)
    alle = set().union(*nye_tester.values())
    return sorted(n for n in alle if utfall.get(n) == {"besto"})


def port(base):
    grenser = tid()
    sjekk()
    funn = svekkelse.funn(base, "HEAD", grenser["nye_tester"])
    tester(grenser["test_sekunder"])
    if gronne := alltid_gronne(base, grenser["test_sekunder"]):
        funn["rod"] = [f"{n} er grønn også uten endringen" for n in gronne]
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
