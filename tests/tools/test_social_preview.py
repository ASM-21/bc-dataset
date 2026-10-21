import json

import pytest
from PIL import Image

from tools import social_preview


@pytest.fixture
def root(tmp_path):
    (tmp_path / "project.json").write_text(json.dumps({
        "repo_name": "SYNTHETIC-repo",
        "repo_url": "https://github.com/ASM-21/SYNTHETIC-repo",
        "description": "A synthetic description used only to test the image renderer.",
    }), "utf-8")
    return tmp_path


def test_size_and_determinism(root):
    out = root / ".github" / "social-preview.png"
    assert social_preview.main(["--root", str(root)]) == 0
    first = out.read_bytes()
    with Image.open(out) as image:
        assert image.size == (1280, 640)
        assert image.format == "PNG"
    out.unlink()
    assert social_preview.main(["--root", str(root)]) == 0
    assert out.read_bytes() == first


def test_check_passes_then_fails_when_project_changes(root, capsys):
    assert social_preview.main(["--root", str(root)]) == 0
    assert social_preview.main(["--root", str(root), "--check"]) == 0
    project = json.loads((root / "project.json").read_text("utf-8"))
    project["repo_name"] = "SYNTHETIC-renamed"
    (root / "project.json").write_text(json.dumps(project), "utf-8")
    assert social_preview.main(["--root", str(root), "--check"]) == 1
    assert "does not match" in capsys.readouterr().err


def test_check_fails_when_missing(root):
    assert social_preview.main(["--root", str(root), "--check"]) == 1


def test_different_text_changes_pixels():
    a = social_preview.render("SYNTHETIC-a", "One line.", "https://example.invalid/a")
    b = social_preview.render("SYNTHETIC-b", "One line.", "https://example.invalid/a")
    assert a.tobytes() != b.tobytes()


def test_non_ascii_is_refused(root, capsys):
    assert social_preview.main(["--root", str(root), "--description", "café"]) == 2
    assert "plain ASCII" in capsys.readouterr().err


def test_overlong_description_is_refused(root, capsys):
    long_text = "word " * 120
    assert social_preview.main(["--root", str(root), "--description", long_text]) == 2
    assert "more than three lines" in capsys.readouterr().err
