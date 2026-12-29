import fcntl
from pathlib import Path
from unittest.mock import Mock

import pytest
from conftest import Prove, nytt_verksted
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from verktoy.ko import Ko, legg_pa
from verktoy.skall import Stopp, Utfall, fellesmappe, git


def kjor(prove):
    linjer = []
    Ko(prove, linjer.append).kjor()
    return linjer


def test_naboene_til_en_rod_kandidat_lander(verksted):
    for navn, innhold in [("a", "ok"), ("b", "rød"), ("c", "ok")]:
        verksted.kandidat(navn, {navn: innhold})
    kjor(Prove())
    assert verksted.main() == ["a", "c"]
    assert [g.rsplit("-", 1)[0] for g in verksted.grener()] == ["avvist/b"]


def test_rod_kandidat_slipper_ikke_inn_pa_ryggen_av_den_neste(verksted):
    verksted.kandidat("rod", {"a": "rød"})
    verksted.kandidat("reparasjon", {"reparert": "ok"})
    kjor(Prove())
    assert verksted.main() == ["reparasjon"]


def test_innhold_som_alt_er_landet_ryddes_bort(verksted):
    verksted.kandidat("a", {"a": "ok"})
    verksted.kandidat("samme", {"a": "ok"})
    kjor(Prove())
    assert verksted.main() == ["a"]
    assert verksted.grener() == set()


def test_koen_stopper_nar_den_ikke_kommer_videre(verksted, monkeypatch):
    monkeypatch.setattr(Ko, "slett", lambda *_: None)
    verksted.kandidat("a", {"a": "ok"})
    with pytest.raises(Stopp, match="ikke videre"):
        kjor(Prove())


def test_en_rod_kandidat_far_vite_hvilken_commit_som_ble_provd(verksted):
    prove = Prove()
    sha = verksted.kandidat("a", {"a": "rød"})
    kjor(prove)
    grunn, provd = prove.avvisninger["a"]
    assert grunn == f"porten er rød på {provd[:7]}"
    assert f"Kandidat: {sha}" in git("log", "-1", "--format=%B", provd)


def test_konflikt_med_en_rod_nabo_er_ikke_grunn_til_avvisning(verksted):
    verksted.kandidat("forst", {"fil": "rød"})
    verksted.kandidat("sist", {"fil": "ok"})
    kjor(Prove())
    assert verksted.main() == ["sist"]


def test_kritiske_endringer_proves_alene(verksted):
    prove = Prove()
    for navn, fil in [("a", "a"), ("b", "kjerne/b"), ("c", "c"), ("d", "d")]:
        verksted.kandidat(navn, {fil: "ok"})
    kjor(prove)
    assert [len(bunke) for bunke in prove.provd] == [1, 1, 2]
    assert verksted.main() == ["a", "b", "c", "d"]


def test_port_uten_svar_lander_ingenting_og_avviser_ingen(verksted):
    verksted.kandidat("a", {"a": "henger"})
    with pytest.raises(Stopp, match="ikke svar"):
        kjor(Prove())
    assert verksted.main() == []
    assert verksted.grener() == {"kandidat/a"}


def test_gronn_kandidat_foran_en_uten_svar_lander(verksted):
    verksted.kandidat("a", {"a": "ok"})
    verksted.kandidat("b", {"b": "henger"})
    with pytest.raises(Stopp, match="ikke svar"):
        kjor(Prove())
    assert verksted.main() == ["a"]
    assert verksted.grener() == {"kandidat/b"}


@pytest.mark.parametrize(
    ("dommer", "landet", "grener"),
    [
        ({}, [], {"kandidat/a"}),
        ({"claude": True}, [], {"kandidat/a"}),
        ({"claude-fable": True}, [], {"kandidat/a"}),
        ({"gpt-6.3-astra": True}, ["a"], set()),
        ({"gpt": True, "gemini": False}, [], None),
    ],
)
def test_bare_en_annen_modellfamilie_kan_godkjenne(verksted, dommer, landet, grener):
    prove = Prove()
    prove.dommene[verksted.kandidat("a", {"a": "ok"})] = dommer
    kjor(prove)
    assert verksted.main() == landet
    if grener is None:
        assert next(iter(verksted.grener())).startswith("avvist/a-")
    else:
        assert verksted.grener() == grener


def test_kandidaten_kan_ikke_senke_kravene_til_seg_selv(verksted):
    prove = Prove()
    prove.dommene[verksted.kandidat("a", {"rammeverk.toml": 'risiko = "lett"'})] = {}
    kjor(prove)
    assert verksted.main() == []


def test_commiten_pa_main_sier_hvem_som_bygde_og_kontrollerte(verksted, monkeypatch):
    with monkeypatch.context() as m:
        m.setenv("GIT_AUTHOR_NAME", "Byggeren")
        sha = verksted.kandidat("a", {"a": "ok"})
    kjor(Prove())
    verksted.main()
    tekst = git("log", "-1", "--format=%an%n%B", "origin/main")
    assert tekst.startswith("Byggeren\n")
    for linje in ("Oppgave: a", "Bygger: claude-opus", "Kontrollert-av: gpt", f"Kandidat: {sha}"):
        assert linje in tekst


def test_endring_folger_ikke_en_flyttet_fil_inn_i_kritisk_kode(verksted):
    linjer = [f"{nr}\n" for nr in range(20)]
    verksted.commit("lag", {"docs/ny.py": "".join(linjer)})
    git("push", "-q", "origin", "main")
    prove = Prove()
    prove.dommene[verksted.kandidat("a", {"docs/ny.py": "".join(["42\n", *linjer])})] = {}
    Path("kjerne").mkdir()
    git("mv", "docs/ny.py", "kjerne/ny.py")
    verksted.commit("flytt", {})
    git("push", "-q", "origin", "main")
    kjor(prove)
    assert verksted.main() == ["lag", "flytt"]
    assert prove.avvisninger["a"][0] == "konflikt med main"


def mens_porten_kjorer(monkeypatch, prove, gjor):
    ekte, hendelser = prove.vent, [gjor]

    def vent(*argumenter):
        svar = ekte(*argumenter)
        if hendelser:
            hendelser.pop()()
        return svar

    monkeypatch.setattr(prove, "vent", vent)


def test_avslag_mens_porten_kjorer_stopper_landingen(verksted, monkeypatch):
    prove = Prove()
    sha = verksted.kandidat("a", {"a": "ok"})
    avslag = {"gpt": True, "gemini": False}
    mens_porten_kjorer(monkeypatch, prove, lambda: prove.dommene.update({sha: avslag}))
    kjor(prove)
    assert verksted.main() == []
    assert prove.avvisninger["a"][0] == "avvist i kontrollen"


def test_ny_versjon_mens_porten_kjorer_erstatter_den_gamle(verksted, monkeypatch):
    prove = Prove()
    verksted.kandidat("a", {"a": "rød"})
    mens_porten_kjorer(monkeypatch, prove, lambda: verksted.kandidat("a", {"a": "ny"}))
    kjor(prove)
    assert verksted.main() == ["a"]
    assert git("show", "origin/main:a") == "ny"
    assert prove.avvisninger == {}


def test_koen_ber_om_ny_start_nar_den_har_landet_ny_kode_for_seg_selv(verksted):
    verksted.kandidat("ny-ko", {"verktoy/ko.py": "ok"})
    verksted.kandidat("a", {"kjerne/a": "ok"})
    assert Ko(Prove(), print).kjor() is True
    assert verksted.main() == ["ny-ko"]
    assert Ko(Prove(), print).kjor() is False
    assert verksted.main() == ["ny-ko", "a"]


def test_avbrudd_gir_ikke_en_rod_kandidat_ny_sjanse(verksted, monkeypatch):
    prove = Prove()
    sha = verksted.kandidat("a", {"a": "rød"})
    with monkeypatch.context() as m:
        m.setattr(Ko, "avvis", Mock(side_effect=KeyboardInterrupt))
        with pytest.raises(KeyboardInterrupt):
            kjor(prove)
    monkeypatch.setattr(prove, "fasit", lambda _: Utfall.GRONN)
    monkeypatch.setenv("GIT_COMMITTER_DATE", "1900000000 +0000")
    prove.dommene[sha] = {"gpt": True, "gemini": True}
    kjor(prove)
    assert verksted.main() == []
    assert "rød" in prove.avvisninger["a"][0]


def test_opprydding_tar_rester_etter_et_avbrudd_men_ikke_grenene_til_andre(verksted):
    rest = git("rev-parse", "main")
    git("push", "-q", "origin", f"{rest}:refs/heads/ko/{rest}")
    verksted.kandidat("a", {"a": "ok"})
    sha = verksted.kandidat("b", {"b": "rød"})
    git("push", "-q", "origin", "main:refs/heads/ko/utkast")
    kjor(Prove())
    assert verksted.main() == ["a"]
    assert verksted.grener() == {"ko/utkast", f"avvist/b-{sha[:7]}"}
    assert git("for-each-ref", "refs/ko/provd") == ""


def test_bare_en_ko_om_gangen(verksted):
    verksted.kandidat("a", {"a": "ok"})
    with (fellesmappe() / "ko.las").open("w") as fil:
        fcntl.flock(fil, fcntl.LOCK_SH)
        with pytest.raises(Stopp, match="kjører alt"):
            kjor(Prove())
    assert verksted.main() == []


@pytest.mark.parametrize(
    "trailer",
    [
        "Oppgave: a",
        "Bygger: claude",
        "",
        "Oppgave: a\nBygger:",
        "Oppgave:\nBygger: claude",
        "Oppgave: a\nBygger: opus",
        "Oppgave: a\nBygger: gpt\nBygger: claude",
        "Oppgave: a\nBygger: gpt\nbygger : claude",
        "Oppgave: a\nBygger: claude\nKontrollert-av: gpt",
    ],
)
def test_kandidat_uten_sporene_avvises(verksted, trailer):
    sha = verksted.commit("a", {"a": "ok"}, trailer)
    git("push", "-q", "origin", f"{sha}:refs/heads/kandidat/a")
    prove = Prove()
    kjor(prove)
    assert verksted.main() == []
    assert "i meldingen" in prove.avvisninger["a"][0]


def test_uvanlige_linjeskift_i_navn_og_oppgave_stopper_ikke_koen(verksted):
    git("switch", "-q", "--detach")
    sha = verksted.commit("a", {"a": "ok"}, "Oppgave: to\u2028linjer\nBygger: claude")
    git("push", "-q", "origin", f"{sha}:refs/heads/kandidat/a\u2028a")
    git("switch", "-q", "main")
    verksted.kandidat("b", {"b": "ok"})
    kjor(Prove())
    assert verksted.main() == ["a", "b"]


@pytest.mark.parametrize("foreldre", [[], ["main", "main~1"]])
def test_kandidat_uten_en_forelder_avvises_og_de_andre_lander(verksted, foreldre):
    verksted.commit("mer", {"mer": "ok"})
    git("push", "-q", "origin", "main")
    valg = [f"-p{f}" for f in foreldre]
    sha = git("commit-tree", "main^{tree}", *valg, inn="a\n\nOppgave: a\nBygger: claude")
    git("push", "-q", "origin", f"{sha}:refs/heads/kandidat/a")
    verksted.kandidat("b", {"b": "ok"})
    prove = Prove()
    kjor(prove)
    assert verksted.main() == ["mer", "b"]
    assert "én commit" in prove.avvisninger["a"][0]


def test_kandidat_med_flere_commiter_avvises(verksted):
    verksted.commit("en", {"a": "ok"})
    sha = verksted.commit("to", {"b": "ok"}, "Oppgave: a\nBygger: claude")
    git("push", "-q", "origin", f"{sha}:refs/heads/kandidat/a")
    prove = Prove()
    kjor(prove)
    assert verksted.main() == []
    assert "én commit" in prove.avvisninger["to"][0]


ENDRING = st.tuples(st.sampled_from(["x", "ikke-x", "y"]), st.sampled_from(["ok", "ny", "rød"]))


@pytest.mark.parametrize("antall", range(1, 6))
@settings(max_examples=6, deadline=None, phases=(Phase.generate,))
@given(data=st.data())
def test_uansett_rekkefolge_er_main_gronn_og_ingen_uskyldig_avvist(antall, data):
    endringer = data.draw(st.lists(ENDRING, min_size=antall, max_size=antall))
    with nytt_verksted() as verksted:
        prove = Prove()
        shaer = {}
        for nr, (fil, innhold) in enumerate(endringer):
            shaer[f"k{nr}"] = verksted.kandidat(f"k{nr}", {fil: innhold})
        kjor(prove)

        landet = verksted.main()
        commiter = git("rev-list", "origin/main").splitlines()
        assert all(prove.fasit(c) is Utfall.GRONN for c in commiter)
        assert git("rev-list", "--merges", "origin/main") == ""
        assert not {g for g in verksted.grener() if g.startswith(("kandidat/", "ko/"))}
        for navn, (grunn, provd) in prove.avvisninger.items():
            assert navn not in landet
            if provd:
                assert git("rev-parse", f"{provd}^") in commiter
                assert prove.fasit(provd) is Utfall.ROD
            else:
                assert grunn == "konflikt med main"
                assert legg_pa("origin/main", shaer[navn], []) is None
