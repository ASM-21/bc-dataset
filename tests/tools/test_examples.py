import subprocess

import pytest

from tools import examples

FENCE = "```"


def write_doc(tmp_path, body: str, info: str = "console example"):
    doc = tmp_path / "README.md"
    doc.write_text(f"# Doc\n\n{FENCE}{info}\n{body}{FENCE}\n", encoding="utf-8")
    return doc


def run(tmp_path, *files):
    return examples.main([*map(str, files), "--root", str(tmp_path)])


def test_passing_example(tmp_path, capsys):
    write_doc(tmp_path, "$ echo hello\nhello\n$ printf 'a\\nb\\n'\na\nb\n")
    assert run(tmp_path) == 0
    assert "2 command(s)" in capsys.readouterr().out


def test_failing_example_shows_diff(tmp_path, capsys):
    # Planted defect: the doc promises output the command does not print.
    write_doc(tmp_path, "$ echo actual\nexpected\n")
    assert run(tmp_path) == 1
    err = capsys.readouterr().err
    assert "README.md:4: $ echo actual" in err
    assert "-expected" in err
    assert "+actual" in err


def test_ellipsis_matches_any_number_of_lines(tmp_path):
    write_doc(tmp_path, "$ printf 'first\\nx\\ny\\nlast\\n'\nfirst\n...\nlast\n")
    assert run(tmp_path) == 0
    write_doc(tmp_path, "$ printf 'first\\nlast\\n'\nfirst\n...\nlast\n")
    assert run(tmp_path) == 0  # "..." also matches zero lines


@pytest.mark.parametrize(
    ("expected", "actual", "result"),
    [
        (["a", "...", "d"], ["a", "b", "c", "d"], True),
        (["..."], [], True),
        (["a", "..."], ["a"], True),
        (["a", "...", "d"], ["a", "b", "c"], False),
        (["a"], ["a", "b"], False),
        (["...", "c", "...", "c"], ["c", "x", "c"], True),
    ],
)
def test_lines_match(expected, actual, result):
    assert examples.lines_match(expected, actual) is result


def test_nonzero_exit_fails_unless_declared(tmp_path, capsys):
    write_doc(tmp_path, "$ echo oops; exit 3\noops\n")
    assert run(tmp_path) == 1
    assert "exit code 3, expected 0" in capsys.readouterr().err
    write_doc(tmp_path, "$ echo oops; exit 3\noops\n", info="console example exit=3")
    assert run(tmp_path) == 0


def test_declared_exit_applies_to_last_command_only(tmp_path):
    write_doc(tmp_path, "$ false\n$ true\n", info="console example exit=1")
    assert run(tmp_path) == 1


def test_stderr_is_part_of_output(tmp_path):
    write_doc(tmp_path, "$ echo to-stderr >&2\nto-stderr\n")
    assert run(tmp_path) == 0


def test_timeout(tmp_path, capsys):
    write_doc(tmp_path, "$ sleep 5\n", info="console example timeout=0.2")
    assert run(tmp_path) == 1
    assert "timed out" in capsys.readouterr().err


def test_other_fences_are_ignored_and_zero_examples_pass(tmp_path, capsys):
    write_doc(tmp_path, "$ exit 1\n", info="console")
    assert run(tmp_path) == 0
    assert "no console examples" in capsys.readouterr().out


def test_malformed_block(tmp_path, capsys):
    write_doc(tmp_path, "output with no command\n")
    assert run(tmp_path) == 2
    write_doc(tmp_path, "$ true\n", info="console example colour=red")
    assert run(tmp_path) == 2


def test_commands_run_from_repo_root(tmp_path):
    (tmp_path / "marker.txt").write_text("here\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "USAGE.md").write_text(f"{FENCE}console example\n$ cat marker.txt\nhere\n{FENCE}\n",
                                   encoding="utf-8")
    assert run(tmp_path) == 0


def test_modifying_a_tracked_file_fails(tmp_path, capsys):
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "tracked.txt").write_text("v1\n", encoding="utf-8")
    write_doc(tmp_path, "$ echo v2 > tracked.txt\n")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run([*git, "commit", "-q", "--no-gpg-sign", "-m", "x"], cwd=tmp_path, check=True)
    assert run(tmp_path) == 1
    assert "modified tracked files" in capsys.readouterr().err
