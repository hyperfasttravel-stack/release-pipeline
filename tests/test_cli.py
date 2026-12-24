from pathlib import Path
from release_check.cli import bump, find_version, render_readme, render_testing, REQUIRED_FILES


def test_bump_patch():
    assert bump("1.0.0", "patch") == "1.0.1"


def test_bump_minor():
    assert bump("1.0.0", "minor") == "1.1.0"


def test_bump_major():
    assert bump("1.0.0", "major") == "2.0.0"


def test_render_readme_contains_sections():
    meta = {"project": {
        "name": "Demo",
        "description": "Desc",
        "stack": ["Python"],
        "features": ["Feat"],
        "install": ["pip install demo"],
    }}
    out = render_readme(meta, "1.0.0", "### [1.0.0] — 2026-12-21\n- init")
    assert "# Demo" in out
    assert "## Стек" in out
    assert "## Changelog" in out
    assert "## Лицензия" in out


def test_render_testing_contains_version():
    meta = {"project": {"name": "Demo", "features": ["Feat"]}}
    out = render_testing(meta, "1.0.0")
    assert "**Версия:** 1.0.0" in out
    assert "## Что проверялось" in out
    assert "- [ ] Feat" in out

def test_auto_discover_meta(tmp_path):
    from release_check.cli import auto_discover_meta
    (tmp_path / "requirements.txt").write_text("pyyaml\npillow\n", encoding="utf-8")
    (tmp_path / "app.py").write_text('"""Тестовое приложение"""\nif __name__ == "__main__":\n    pass\n', encoding="utf-8")
    meta = auto_discover_meta(tmp_path)
    p = meta["project"]
    assert p["description"] == "Тестовое приложение"
    assert "pyyaml" in p["stack"]
    assert "python -m app" in p["usage"]

