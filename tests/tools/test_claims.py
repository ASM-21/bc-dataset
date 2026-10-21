import textwrap

import pytest

from tools import claims

PRODUCER = textwrap.dedent(
    """
    CLAIMS = {
        "row-count": lambda: "3",
        "label": lambda: "alpha beta",
    }
    """
)


def make_repo(tmp_path, readme: str, docs: dict[str, str] | None = None,
              caveats: str | None = None, producer: str = PRODUCER):
    (tmp_path / "claims").mkdir()
    (tmp_path / "claims" / "demo.py").write_text(producer, encoding="utf-8")
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    (tmp_path / "docs").mkdir()
    for name, text in (docs or {}).items():
        (tmp_path / "docs" / name).write_text(text, encoding="utf-8")
    if caveats is not None:
        (tmp_path / "caveats.txt").write_text(caveats, encoding="utf-8")
    return tmp_path


def run(tmp_path, *args):
    return claims.main([*args, "--root", str(tmp_path)])


def test_matching_claims_pass(tmp_path, capsys):
    make_repo(tmp_path, "We have <!-- claim:row-count -->3<!-- /claim --> rows.\n",
              {"A.md": "Label: <!-- claim:label -->alpha beta<!-- /claim -->\n"})
    assert run(tmp_path) == 0
    assert "2 marker(s)" in capsys.readouterr().out


def test_drifted_claim_fails_with_expected_and_found(tmp_path, capsys):
    # Planted defect: the doc says 4, the producer says 3.
    make_repo(tmp_path, "intro\n\nWe have <!-- claim:row-count -->4<!-- /claim --> rows.\n")
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "README.md:3" in err
    assert "expected: '3'" in err
    assert "found:    '4'" in err


def test_write_mode_rewrites_and_then_check_passes(tmp_path):
    repo = make_repo(tmp_path, "Rows: <!-- claim:row-count -->old<!-- /claim -->.\n"
                               "`<!-- claim:row-count -->code<!-- /claim -->` stays.\n")
    assert run(repo, "--write") == 0
    text = (repo / "README.md").read_text("utf-8")
    assert "Rows: <!-- claim:row-count -->3<!-- /claim -->." in text
    assert "code<!-- /claim -->` stays" in text  # markers inside code are examples
    assert run(repo) == 0


def test_unknown_claim_id_fails(tmp_path, capsys):
    make_repo(tmp_path, "<!-- claim:nobody-makes-this -->1<!-- /claim -->\n")
    assert run(tmp_path) == 1
    assert "has no producer" in capsys.readouterr().err


def test_zero_markers_pass_with_note(tmp_path, capsys):
    make_repo(tmp_path, "No numbers here.\n")
    assert run(tmp_path) == 0
    assert "no claim markers found" in capsys.readouterr().out


def test_unclosed_marker_is_setup_error(tmp_path, capsys):
    make_repo(tmp_path, "<!-- claim:row-count -->3 and no closing marker\n")
    assert run(tmp_path) == 2
    assert "matching" in capsys.readouterr().err


def test_duplicate_ids_across_producers_is_setup_error(tmp_path):
    repo = make_repo(tmp_path, "x\n")
    (repo / "claims" / "other.py").write_text('CLAIMS = {"label": lambda: "z"}\n', "utf-8")
    assert run(repo) == 2


def test_producer_must_return_str(tmp_path, capsys):
    make_repo(tmp_path, "<!-- claim:n -->3<!-- /claim -->\n",
              producer='CLAIMS = {"n": lambda: 3}\n')
    assert run(tmp_path) == 2
    assert "not str" in capsys.readouterr().err


def test_caveat_present_once_passes(tmp_path):
    make_repo(tmp_path, "x\n", {"ACCURACY.md": "<!-- caveat:small-sample -->Small sample.\n"},
              caveats="# comment\nsmall-sample\n")
    assert run(tmp_path) == 0


def test_deleted_caveat_fails(tmp_path, capsys):
    # Planted defect: caveats.txt protects a caveat that is no longer in the docs.
    make_repo(tmp_path, "x\n", {"ACCURACY.md": "The caveat paragraph was removed.\n"},
              caveats="small-sample\n")
    assert run(tmp_path) == 1
    assert "small-sample" in capsys.readouterr().err


def test_duplicated_caveat_fails(tmp_path, capsys):
    make_repo(tmp_path, "<!-- caveat:c1 -->a\n", {"B.md": "<!-- caveat:c1 -->b\n"},
              caveats="c1\n")
    assert run(tmp_path) == 1
    assert "exactly once" in capsys.readouterr().err


def test_docs_inputs_are_not_scanned(tmp_path):
    repo = make_repo(tmp_path, "x\n")
    (repo / "docs" / "inputs" / "sibling").mkdir(parents=True)
    (repo / "docs" / "inputs" / "sibling" / "README.md").write_text(
        "<!-- claim:sibling-only -->9<!-- /claim -->\n", "utf-8")
    assert run(repo) == 0


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("There are 60 days.", ["60"]),
        ("Uses version 15.6 and v1.2 and 1.2.3.", []),
        ("Released in 2026.", []),
        ("## 3. Heading\n1. first item", []),
        ("See section 5 and https://example.org/page/42 and [x](a/7).", []),
        ("Count: <!-- claim:n -->42<!-- /claim -->.", []),
        ("Ratio 1.5 and size 1280x640 and id A6.", ["1.5"]),
        ("On 2026-10-19 it ran.", ["2026-10-19"]),
    ],
)
def test_loose_number_detection(text, expected):
    assert [n for _, n, _ in claims.loose_numbers(text)] == expected


def test_lint_numbers_ignores_console_examples_and_never_fails(tmp_path, capsys):
    make_repo(tmp_path, "We saw 12 rows.\n\n```console example\n$ echo 99\n99\n```\n")
    assert run(tmp_path, "--lint-numbers") == 0
    out = capsys.readouterr().out
    assert "README.md:1: 12" in out
    assert "99" not in out.split("lint-numbers:")[0]
