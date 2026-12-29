import contextlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from verktoy import dokumenter, github, port, svekkelse
from verktoy.github import GitHub
from verktoy.kandidat import pakk
from verktoy.ko import hent
from verktoy.skall import Stopp, Utfall, git

RUFF_AV = "# no" + "qa: F401"


def test_borte_tester_og_sjekker_som_slas_av_blir_funnet(verksted):
    base = verksted.commit("base", {"tests/test_a.py": "def test_a(): pass\ndef test_b(): pass\n"})
    etter = "import os  " + RUFF_AV + "\ndef test_a(): pass\ndef test_c(): pass\ndef test_d(): pass"
    verksted.commit("etter", {"tests/test_a.py": etter})
    funn = svekkelse.funn(base, "HEAD", 1)
    assert funn["svekket"] == ["testen test_b er borte", f"slår av en sjekk: import os  {RUFF_AV}"]
    assert funn["tak"] == ["2 nye tester, taket er 1"]


def test_ny_test_som_er_gronn_uten_endringen_blir_funnet(verksted):
    base = verksted.commit("base", {"kode.py": "def f(): return 1\n", "tests/conftest.py": ""})
    test = "import sys; sys.path.insert(0, '.')\nfrom kode import f\n"
    test += "def test_ekte(): assert f() == 2\ndef test_tom(): assert f()\n"
    ny = "from finnes_ikke_for import g\ndef test_ny_modul(): assert g\n"
    filer = {"tests/test_kode.py": test, "tests/test_ny.py": ny, "finnes_ikke_for.py": "g = 1\n"}
    verksted.commit("etter", {"kode.py": "def f(): return 2\n"} | filer)
    assert port.alltid_gronne(base, 60) == ["test_tom"]
    assert git("worktree", "list").count("\n") == 0


@pytest.mark.parametrize(
    "kode",
    [
        "import pytest\n@pytest.mark.sk" + "ip\ndef test_a(): pass\ndef test_b(): pass\n",
        "class Feilnavn:\n    def test_a(self): pass\ndef test_b(): pass\n",
        "",
    ],
)
def test_tester_som_ikke_kjores_er_rodt(verksted, kode):
    verksted.commit("a", {"tests/test_a.py": kode})
    with pytest.raises(Stopp):
        port.tester(60)


@pytest.mark.parametrize(
    ("ende", "utfall"),
    [
        ("success", Utfall.GRONN),
        ("failure", Utfall.ROD),
        ("skipped", Utfall.UAVKLART),
        ("neutral", Utfall.UAVKLART),
        ("cancelled", Utfall.UAVKLART),
    ],
)
def test_bare_success_er_gront(monkeypatch, ende, utfall):
    hub = object.__new__(GitHub)
    svar = {"check_runs": [{"status": "completed", "conclusion": ende}]}
    monkeypatch.setattr(GitHub, "api", lambda *_a, **_k: svar)
    assert hub.vent(["a"], 5) == {"a": utfall}


@pytest.mark.parametrize(("pauser", "landet"), [((0, 0), True), ((0,), False)])
def test_landingen_proves_en_gang_per_pause(monkeypatch, pauser, landet):
    svar = [subprocess.CompletedProcess([], kode, "", "avvist") for kode in (1, 0)]
    monkeypatch.setattr(github, "git", lambda *_a, **_k: "nokkel")
    monkeypatch.setattr(github, "kjor", lambda *_a, **_k: svar.pop(0))
    hub = object.__new__(GitHub)
    hub.repo = "eier/repo"
    with contextlib.nullcontext() if landet else pytest.raises(Stopp, match="avviste landingen"):
        hub.flytt_main("abc1234", pauser)
    assert len(svar) == 2 - len(pauser)


def test_kandidaten_er_en_commit_med_sporene_fra_alle(verksted):
    git("switch", "-q", "-c", "gren")
    verksted.commit("Første", {"a": "1"}, "Unntak: tak: mange små")
    verksted.commit("Andre", {"a": "2"}, "Unntak: rod: kartlegging")
    hent()
    sha = pakk("Lag a", "claude-opus")
    assert git("rev-parse", f"{sha}^") == git("rev-parse", "origin/main")
    assert git("show", f"{sha}:a") == "2"
    tekst = git("log", "-1", "--format=%B", sha)
    assert tekst.startswith("Første\n")
    for linje in ("Oppgave: Lag a", "Bygger: claude-opus", "Unntak: tak:", "Unntak: rod:"):
        assert linje in tekst


@pytest.mark.parametrize(
    ("regel", "kode"),
    [
        ("ingen-kommentarer", "a = 1  # forklaring\n"),
        ("ingen-docstrings", 'def f():\n    """Hva f gjør."""\n    return 1\n'),
        ("tidsgrense", 'import subprocess\n\nsubprocess.run(["ls"], check=True)\n'),
    ],
)
def test_reglene_stopper_det_de_skal(tmp_path, regel, kode):
    (tmp_path / "feil.py").write_text(kode)
    rot = Path(port.__file__).parents[1]
    kommando = ["ast-grep", "scan", "--json", "-c", rot / "sgconfig.yml", tmp_path]
    svar = subprocess.run(kommando, capture_output=True, text=True, check=False, timeout=30)
    assert {funn["ruleId"] for funn in json.loads(svar.stdout)} == {regel}


def test_dokumenter_som_viser_til_noe_som_ikke_finnes(tmp_path):
    (tmp_path / "justfile").write_text("python := 'x'\n\ntest *filer:\n    x\n")
    (tmp_path / "README.md").write_text("`just test a` og `just borte`, `docs/borte.md`\n")
    (tmp_path / "AGENTS.md").write_text("linje\n" * 61)
    skill = tmp_path / ".agents/skills/navn/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: annet\ndescription: x\n---\n")
    feil = dokumenter.alle_feil(tmp_path)
    assert [f.split(":")[0] for f in feil] == [
        "AGENTS.md",
        "README.md",
        "README.md",
        str(skill.relative_to(tmp_path)),
    ]


def test_koen_kjenner_igjen_gront_nar_den_er_startet_som_program():
    kode = (
        "import runpy, verktoy.github as g\n"
        "m = runpy.run_module('verktoy.ko', run_name='ikke_main')\n"
        "assert m['Utfall'] is g.Utfall"
    )
    svar = subprocess.run(
        [sys.executable, "-c", kode], check=False, timeout=30, cwd=Path(port.__file__).parents[1]
    )
    assert svar.returncode == 0
