import re
import subprocess
import sys
from pathlib import Path

STI = re.compile(r"`((?:\.?[\w-]+/)+[\w.-]*|[\w.-]+\.(?:md|toml|py|yml))`")
OPPSKRIFT = re.compile(r"`just ([a-z-]+)")
HODE = re.compile(r"\A---\nname: (?P<navn>[a-z0-9-]+)\ndescription: (?P<hva>.+)\n---\n")
TAK = {"AGENTS.md": 60, "SKILL.md": 80}


def oppskrifter(rot):
    kommando = ["just", "--justfile", rot / "justfile", "--summary"]
    svar = subprocess.run(kommando, capture_output=True, text=True, check=True, timeout=30)
    return set(svar.stdout.split())


def feil_i(fil, rot, kjente):
    tekst = fil.read_text()
    navn = fil.relative_to(rot)
    linjer = len(tekst.splitlines())
    if linjer > TAK.get(fil.name, linjer):
        yield f"{navn}: {linjer} linjer, taket er {TAK[fil.name]}"
    for sti in STI.findall(tekst):
        if not (rot / sti).exists() and not (fil.parent / sti).exists():
            yield f"{navn}: `{sti}` finnes ikke"
    for oppskrift in OPPSKRIFT.findall(tekst):
        if oppskrift not in kjente:
            yield f"{navn}: `just {oppskrift}` finnes ikke"
    if fil.name == "SKILL.md":
        hode = HODE.match(tekst)
        if not hode or hode["navn"] != fil.parent.name:
            yield f"{navn}: hodet må ha name lik mappenavnet, og description på én linje"


def alle_feil(rot):
    filer = [rot / "AGENTS.md", rot / "README.md", *sorted(rot.glob(".agents/skills/*/SKILL.md"))]
    kjente = oppskrifter(rot)
    return [feil for fil in filer for feil in feil_i(fil, rot, kjente)]


def main():
    if feil := alle_feil(Path.cwd()):
        sys.exit("\n".join(feil))


if __name__ == "__main__":
    main()
