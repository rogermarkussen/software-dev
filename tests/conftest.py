import contextlib
import tempfile
from pathlib import Path

import pytest

from verktoy.skall import Utfall, git

OPPSETT = """
risiko = "{risiko}"
uten_kontroll = ["docs/**"]
kritisk = ["kjerne/**", "rammeverk.toml"]
[ko]
bunke = 3
vent_sekunder = 1
"""


class Prove:
    def __init__(self):
        self.dommene = {}
        self.avvisninger = {}
        self.provd = []
        self.svar = {}

    def dommer(self, sha):
        return self.dommene.get(sha, {"gpt": True})

    def utfall(self, sha):
        return self.svar.get(sha, Utfall.UAVKLART)

    def fasit(self, sha):
        filer = git("ls-tree", "-r", "--name-only", sha).splitlines()
        innhold = {f: git("show", f"{sha}:{f}") for f in filer}
        if "henger" in innhold.values():
            return Utfall.UAVKLART
        if "reparert" in innhold:
            return Utfall.GRONN
        kolliderer = {"x", "ikke-x"} <= innhold.keys()
        return Utfall.ROD if "rød" in innhold.values() or kolliderer else Utfall.GRONN

    def vent(self, shaer, _sekunder):
        self.provd.append(list(shaer))
        sendt = git("ls-remote", "origin", "refs/heads/ko/*")
        nye = [sha for sha in shaer if f"refs/heads/ko/{sha}" in sendt and sha not in self.svar]
        self.svar |= {sha: self.fasit(sha) for sha in nye}
        return {sha: self.utfall(sha) for sha in shaer}

    def flytt_main(self, sha):
        git("push", "-q", "origin", f"{sha}:refs/heads/main")

    def si_fra(self, sha, grunn, provd=None):
        self.avvisninger[git("log", "-1", "--format=%s", sha)] = (grunn, provd)


class Verksted:
    def __init__(self, risiko):
        self.klokke = 1_800_000_000
        git("init", "-q", "--bare", "-b", "main", "../fjern.git")
        git("init", "-q", "-b", "main")
        git("remote", "add", "origin", "../fjern.git")
        self.commit("start", {"rammeverk.toml": OPPSETT.format(risiko=risiko), "grunn": "ok"})
        git("push", "-q", "origin", "main")

    def commit(self, emne, filer, trailer=""):
        self.klokke += 1
        for navn, innhold in filer.items():
            Path(navn).parent.mkdir(parents=True, exist_ok=True)
            Path(navn).write_text(innhold)
        git("add", "-A")
        git(
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            f"{emne}\n\n{trailer}",
            miljo={"GIT_COMMITTER_DATE": f"{self.klokke} +0000"},
        )
        return git("rev-parse", "HEAD")

    def kandidat(self, navn, filer, bygger="claude-opus"):
        git("checkout", "-q", "--detach", "main")
        sha = self.commit(navn, filer, f"Oppgave: {navn}\nBygger: {bygger}")
        git("push", "-q", "origin", f"+{sha}:refs/heads/kandidat/{navn}")
        git("checkout", "-q", "main")
        return sha

    def main(self):
        git("fetch", "-q", "origin")
        return git("log", "--reverse", "--format=%s", "origin/main").splitlines()[1:]

    def grener(self):
        linjer = git("ls-remote", "--heads", "origin").splitlines()
        return {linje.split("refs/heads/")[1] for linje in linjer} - {"main"}


@contextlib.contextmanager
def nytt_verksted(risiko="vanlig"):
    with tempfile.TemporaryDirectory() as rot:
        mappe = Path(rot) / "arbeid"
        mappe.mkdir()
        with contextlib.chdir(mappe):
            yield Verksted(risiko)


@pytest.fixture(autouse=True, scope="session")
def _git_uten_brukeroppsett():
    with pytest.MonkeyPatch.context() as m:
        m.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
        for hvem in ("AUTHOR", "COMMITTER"):
            m.setenv(f"GIT_{hvem}_NAME", "Prøve")
            m.setenv(f"GIT_{hvem}_EMAIL", "prove@example.invalid")
        yield


@pytest.fixture
def verksted():
    with nytt_verksted() as v:
        yield v
