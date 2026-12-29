set shell := ["mise", "exec", "--", "bash", "-euo", "pipefail", "-c"]
set positional-arguments

python := "uv run --frozen python"

[private]
default:
    @just --list --unsorted

[doc("Lint, format, typer, egne regler, dokumenter, arbeidsflyter og hemmeligheter")]
sjekk:
    @{{ python }} -m verktoy.port sjekk

[doc("Retter format og det Ruff kan rette selv")]
rett:
    @uv run --frozen ruff check --fix --exit-zero -q . && uv run --frozen ruff format -q .

[doc("Kjører tester: just test tests/test_ko.py")]
test *filer:
    @{{ python }} -m pytest "$@"

[doc("Alt som må være grønt før main")]
port *valg:
    @{{ python }} -m verktoy.port port "$@"

[doc("Kjører porten og sender grenen som kandidat: just land '<oppgave>' <modell>")]
land oppgave bygger:
    @{{ python }} -m verktoy.kandidat land "$@"

[doc("Kandidatene og hva de venter på")]
kandidater:
    @{{ python }} -m verktoy.kandidat vis

[doc("Oppgaven og endringen, uten hvem som bygde")]
kontroll navn:
    @{{ python }} -m verktoy.kandidat kontroll "$@"

[doc("Dommen fra kontrolløren, med teksten på stdin: just dom <sha> godkjent <modell>")]
dom sha dom modell:
    @{{ python }} -m verktoy.kandidat dom "$@"

[doc("Lander kandidatene som er klare, med køen slik den er på main")]
ko:
    @git fetch -q origin main
    @d=$(mktemp -d); trap 'rm -r "$d"' EXIT; git archive origin/main verktoy | tar -x -C "$d"; kode=0; \
      PYTHONPATH="$d" uv run --frozen python -u -P -m verktoy.ko || kode=$?; \
      if [ $kode = 75 ]; then just ko; else exit $kode; fi

[doc("Lager nøkkelen til køen og regelsettene på GitHub")]
las:
    @{{ python }} -m verktoy.las opp

[doc("Prøver å komme forbi låsen på to måter")]
las-prov:
    @{{ python }} -m verktoy.las prov
