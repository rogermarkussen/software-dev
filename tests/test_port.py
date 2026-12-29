import contextlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from verktoy import dokumenter, github, port, svekkelse
from verktoy.github import GitHub
from verktoy.kandidat import pakk
from verktoy.ko import Kandidat, feil_form, hent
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
    assert port.uten_bevis(base, ["kode.py"], 60) == ["test_tom er grønn også uten endringen"]
    assert git("worktree", "list").count("\n") == 0


INGEN_ROD = ["ingen ny eller endret test er rød uten endringen"]


@pytest.mark.parametrize(
    ("filer", "svar"),
    [
        ({"kode/a.py": "def f(): return 2\n"}, INGEN_ROD),
        ({"kode/a.py": "def f(): return 2\n", "tests/test_a.py": "assert f() > 0"}, INGEN_ROD),
        ({"kode/a.py": "def f(): return 2\n", "tests/test_a.py": "assert f() == 2"}, []),
        ({"kode/ny.py": "", "tests/test_a.py": "import kode.ny"}, []),
        ({"kode/ny.py": "", "tests/test_a.py": "pytest.importorskip('kode.ny')"}, INGEN_ROD),
        ({"kode/ny.py": "", "tests/test_ny.py": "import kode.ny\ndef test_ny(): pass\n"}, []),
        ({"kode/måling.yml": "a: 1\n"}, INGEN_ROD),
        ({"kode/a.py": None, "a.py": "def f(): return 1\n"}, INGEN_ROD),
        ({"annet.py": "a = 1\n"}, []),
    ],
)
def test_kode_som_endres_krever_en_test_som_er_rod_uten_endringen(verksted, filer, svar):
    hode = "import sys, pytest; sys.path.insert(0, '.')\nfrom kode.a import f\ndef test_a(): "
    start = {"kode/a.py": "def f(): return 1\n", "tests/test_a.py": f"{hode}assert f()\n"}
    base = verksted.commit("base", start | {"tests/conftest.py": ""})
    for fil, innhold in filer.items():
        if innhold is None:
            Path(fil).unlink()
    nye = {fil: innhold for fil, innhold in filer.items() if innhold is not None}
    if "tests/test_a.py" in nye:
        nye["tests/test_a.py"] = f"{hode}{nye['tests/test_a.py']}\n"
    verksted.commit("etter", nye)
    assert port.uten_bevis(base, ["kode/**"], 60) == svar


def test_test_som_bare_finnes_med_endringen_er_ikke_bevis(verksted):
    test = "from pathlib import Path\ndef test_a(): pass\n"
    base = verksted.commit("base", {"tests/test_a.py": test})
    test += "if Path('ny.py').exists():\n    def test_ny(): pass\n"
    verksted.commit("etter", {"ny.py": "", "tests/test_a.py": test})
    assert port.uten_bevis(base, ["ny.py"], 60) == INGEN_ROD


def test_kandidaten_kan_ikke_bytte_ut_dokumentsjekken(verksted):
    filer = {
        "verktoy/__init__.py": "",
        "verktoy/dokumenter.py": "",
        "justfile": "",
        "README.md": "",
    }
    verksted.commit("a", filer | {"AGENTS.md": "Se `docs/borte.md`\n"})
    _, _, feil = port.kjor_sjekk("dokumenter", port.SJEKKER["dokumenter"], 30)
    assert "docs/borte.md" in feil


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
    ("ender", "utfall"),
    [
        (["success"], Utfall.GRONN),
        (["failure"], Utfall.ROD),
        (["success", "failure"], Utfall.ROD),
        (["cancelled", "success"], Utfall.GRONN),
        (["skipped"], Utfall.UAVKLART),
        (["neutral"], Utfall.UAVKLART),
        (["cancelled", None], Utfall.UAVKLART),
        ([], Utfall.UAVKLART),
    ],
)
def test_bare_success_er_gront(monkeypatch, ender, utfall):
    hub = object.__new__(GitHub)
    svar = {"check_runs": [{"conclusion": ende} for ende in ender]}
    monkeypatch.setattr(GitHub, "api", lambda *_a, **_k: svar)
    assert hub.vent(["a"], 0) == {"a": utfall}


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
    sha = pakk("Lag a", "claude-opus", hent(), "HEAD")
    assert git("rev-parse", f"{sha}^") == git("rev-parse", "origin/main")
    assert git("show", f"{sha}:a") == "2"
    tekst = git("log", "-1", "--format=%B", sha)
    assert tekst.startswith("Første\n")
    for linje in ("Oppgave: Lag a", "Bygger: claude-opus", "Unntak: tak:", "Unntak: rod:"):
        assert linje in tekst


def test_gamle_spor_folger_ikke_med_i_kandidaten(verksted):
    spor = "Oppgave : gammel\nbygger: gpt\nKontrollert-av: gemini\nKandidat: abc"
    git("switch", "-q", "-c", "gren")
    verksted.commit("a", {"a": "1"}, spor)
    sha = pakk("Lag\na", "claude-opus", hent(), "HEAD")
    assert git("log", "-1", "--format=%B", sha) == "a\n\nOppgave: Lag a\nBygger: claude-opus"
    assert feil_form(Kandidat("a", sha)) is None


def test_landing_i_et_annet_worktree_blir_ikke_slettet_av_kandidaten(verksted):
    git("switch", "-q", "-c", "gren")
    verksted.commit("a", {"a": "1"})
    main = hent()
    git("switch", "-q", "main")
    verksted.commit("nylig", {"nylig-landet": "1"})
    git("push", "-q", "origin", "main")
    hent()
    sha = pakk("Lag a", "claude-opus", main, "gren")
    assert git("diff", "--name-status", f"{sha}^", sha) == "A\ta"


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
    hoved = "import? \"mer/felles.just\"\na := '''\nborte:\n'''\n\ntest *a:\n    x\n"
    (tmp_path / "justfile").write_text(hoved)
    (tmp_path / "mer").mkdir()
    (tmp_path / "mer/felles.just").write_text("felles:\n    x\n")
    tekst = "`just test a`, `just felles` og `just borte`, `docs/borte.md`\n"
    (tmp_path / "README.md").write_text(tekst)
    (tmp_path / "AGENTS.md").write_text("linje\n" * 61)
    skill = tmp_path / ".agents/skills/navn/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: annet\ndescription: x\n---\n")
    feil = dokumenter.alle_feil(tmp_path)
    assert feil == [
        "AGENTS.md: 61 linjer, taket er 60",
        "README.md: `docs/borte.md` finnes ikke",
        "README.md: `just borte` finnes ikke",
        ".agents/skills/navn/SKILL.md: "
        "hodet må ha name lik mappenavnet, og description på én linje",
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
