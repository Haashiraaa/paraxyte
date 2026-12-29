from __future__ import annotations

from pathlib import Path

from paraxyte.languages import count_languages, files_in


def test_only_the_projects_own_programs_are_counted(tmp_path: Path):
    for name in ("app.py", "web/a.js", "web/b.JS", "web/jquery.min.js", "node_modules/x/y.js", "page.html", "main.go", "go"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (tmp_path / "link.py").symlink_to(tmp_path / "app.py")
    assert count_languages(tmp_path) == {"JavaScript": 2, "Python": 1, "Go": 1}
    assert [path.name for path in files_in(tmp_path, "Go", "Python")] == ["app.py", "main.go"]
