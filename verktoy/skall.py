import os
import subprocess
from enum import Enum
from pathlib import Path


class Stopp(Exception):
    pass


class Utfall(Enum):
    GRONN = "grønn"
    ROD = "rød"
    UAVKLART = "uavklart"


def kjor(*kommando, inn=None, tid=60, krev=True, miljo=None, mappe=None):
    ord_ = [str(k) for k in kommando]
    try:
        svar = subprocess.run(
            ord_,
            input=inn,
            capture_output=True,
            text=True,
            timeout=tid,
            check=False,
            env=os.environ | (miljo or {}),
            cwd=mappe,
        )
    except subprocess.TimeoutExpired:
        svar = subprocess.CompletedProcess(ord_, 124, "", f"Brukte mer enn {tid} sekunder.")
    if krev and svar.returncode:
        raise Stopp(f"{' '.join(ord_[:4])} feilet:\n{svar.stderr or svar.stdout}")
    return svar


def git(*argumenter, **valg):
    return kjor("git", "-c", "core.quotepath=off", *argumenter, **valg).stdout.strip()


def endrede(fra, til):
    liste = git("diff-tree", "-r", "--no-renames", "--name-only", "-z", fra, til)
    return [fil for fil in liste.split("\0") if fil]


def fellesmappe():
    return Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))


def linjene(tekst):
    return [linje for linje in tekst.split("\n") if linje]


def trailere(tekst, navn):
    delt = (x.partition(":") for x in linjene(git("interpret-trailers", "--parse", inn=tekst)))
    return [verdi.strip() for nokkel, _, verdi in delt if nokkel.lower() == navn.lower()]


def treffer(fil, monstre):
    return any(Path(fil).full_match(m) for m in monstre)
