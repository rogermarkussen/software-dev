import ast
import re

from verktoy.skall import git, kjor

SLATT_AV = re.compile(
    r"#\s*(?:noqa|type:\s*ignore|ty:\s*ignore|pragma:\s*no cover|ast-grep-ignore)"
    r"|mark\.(?:skip|skipif|xfail)\b|pytest\.(?:skip|xfail)\("
)


def testnavn(kilde):
    noder = ast.walk(ast.parse(kilde))
    funksjoner = (n for n in noder if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef))
    return {f.name for f in funksjoner if f.name.startswith("test_")}


def er_testfil(fil):
    return fil.startswith("tests/") and fil.endswith(".py")


def testene(versjon):
    filer = git("ls-tree", "-r", "--name-only", versjon, "tests/").splitlines()
    return {
        f: testnavn(kjor("git", "show", f"{versjon}:{f}").stdout) for f in filer if er_testfil(f)
    }


def slatt_av(diff):
    lagt_til = (linje[1:] for linje in diff.splitlines() if re.match(r"\+(?!\+\+)", linje))
    return [linje.strip() for linje in lagt_til if SLATT_AV.search(linje)]


def funn(base, hode, tak):
    for_, etter = (set().union(*testene(v).values()) for v in (base, hode))
    svar = {}
    svekket = [f"testen {t} er borte" for t in sorted(for_ - etter)]
    svekket += [f"slår av en sjekk: {x}" for x in slatt_av(git("diff", base, hode))]
    if svekket:
        svar["svekket"] = svekket
    if len(etter - for_) > tak:
        svar["tak"] = [f"{len(etter - for_)} nye tester, taket er {tak}"]
    return svar
