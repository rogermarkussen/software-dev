import fcntl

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
        ({"gpt": True}, ["a"], set()),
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


def test_bare_en_ko_om_gangen(verksted):
    verksted.kandidat("a", {"a": "ok"})
    with (fellesmappe() / "ko.las").open("w") as fil:
        fcntl.flock(fil, fcntl.LOCK_SH)
        with pytest.raises(Stopp, match="kjører alt"):
            kjor(Prove())
    assert verksted.main() == []


@pytest.mark.parametrize("trailer", ["Oppgave: a", "Bygger: claude", ""])
def test_kandidat_uten_sporene_avvises(verksted, trailer):
    sha = verksted.commit("a", {"a": "ok"}, trailer)
    git("push", "-q", "origin", f"{sha}:refs/heads/kandidat/a")
    prove = Prove()
    kjor(prove)
    assert verksted.main() == []
    assert "mangler" in prove.avvisninger["a"][0]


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
        assert all(prove.utfall(c) is Utfall.GRONN for c in commiter)
        assert git("rev-list", "--merges", "origin/main") == ""
        assert not {g for g in verksted.grener() if g.startswith(("kandidat/", "ko/"))}
        for navn, (grunn, provd) in prove.avvisninger.items():
            assert navn not in landet
            if provd:
                assert git("rev-parse", f"{provd}^") in commiter
                assert prove.utfall(provd) is Utfall.ROD
            else:
                assert grunn == "konflikt med main"
                assert legg_pa("origin/main", shaer[navn], []) is None
