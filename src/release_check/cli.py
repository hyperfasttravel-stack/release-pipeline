from pathlib import Path
import re
import subprocess
import tomllib
import typer

app = typer.Typer(help="Упаковка и публикация релиза")

REQUIRED_FILES = ["README.md", "TESTING.md", "LICENSE", ".gitignore"]

LICENSE_TEXT = """MIT License

Copyright (c) 2026 Fast Travel

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

GITIGNORE_TEXT = """__pycache__/
*.py[cod]
*.sqlite3
db.sqlite3
media/
staticfiles/
.env
*.log
*.egg-info/
"""

VERSION_PATTERNS = [
    r"__version__\s*=\s*['\"]([^'\"]+)['\"]",
    r'version\s*=\s*"([^"]+)"',
    r'"version"\s*:\s*"([^"]+)"',
    r"@version\s+([^\s]+)",
]

VERSION_FILES = [
    "pyproject.toml",
    "src/release_check/__init__.py",
    "config/__init__.py",
    "manifest.json",
    "vk-ad-cleaner.user.js",
]


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    typer.echo(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, check=check)


def load_meta(root: Path) -> dict:
    path = root / "release.toml"
    if not path.exists():
        typer.secho("Нет release.toml", fg=typer.colors.RED)
        raise typer.Exit(1)
    with path.open("rb") as f:
        return tomllib.load(f)


def find_version(root: Path) -> tuple[str | None, Path | None]:
    for rel in VERSION_FILES:
        path = root / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in VERSION_PATTERNS:
            m = re.search(pattern, text)
            if m:
                return m.group(1), path
    return None, None


def bump(version: str, part: str) -> str:
    major, minor, patch = map(int, version.split("."))
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def write_version(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def render_readme(meta: dict, version: str, changelog: str) -> str:
    p = meta.get("project", {})
    stack = "\n".join(f"- {s}" for s in p.get("stack", []))
    features = "\n".join(f"- {f}" for f in p.get("features", []))
    install = "\n".join(p.get("install", []))
    return (
        f"![Tests](https://github.com/hyperfasttravel-stack/release-pipeline/actions/workflows/tests.yml/badge.svg)\n\n"
        f"# {p.get('name', 'Проект')}\n\n"
        f"{p.get('description', '')}\n\n"
        f"## Стек\n\n{stack}\n\n"
        f"## Функционал\n\n{features}\n\n"
        f"## Установка и запуск\n\n```bash\n{install}\n```\n\n"
        f"## Использование\n\n```bash\n" + "\n".join(p.get("usage", [])) + "\n```\n\n"
        f"## Changelog\n\n{changelog}\n\nПолный список — в [CHANGELOG.md](./CHANGELOG.md).\n\n"
        f"## Лицензия\n\nMIT — см. [LICENSE](./LICENSE). Подробности — в [TESTING.md](./TESTING.md).\n"
    )


def render_testing(meta: dict, version: str) -> str:
    p = meta.get("project", {})
    checked = set(p.get("checked", []))
    features = "\n".join(
        f"- [{'x' if f in checked else ' '}] {f}" for f in p.get("features", [])
    )
    return (
        f"# Testing Notes — {p.get('name', 'Проект')}\n\n"
        f"**Версия:** {version}  \n"
        f"**Дата:** 2026-12-21\n\n"
        f"## Что проверялось\n\n{features}\n"
    )

@app.command()
def check(root: Path = typer.Option(Path("."), "--root", "-r")):
    """Только проверка (без изменений) — для pre-commit."""
    errors = []
    for name in REQUIRED_FILES:
        if not (root / name).exists():
            errors.append(f"Нет обязательного файла: {name}")
    version, _ = find_version(root)
    if not version:
        errors.append("Не найдена версия")
    if errors:
        typer.secho("❌ Проверка не пройдена:", fg=typer.colors.RED, bold=True)
        for e in errors:
            typer.echo(f"  - {e}")
        raise typer.Exit(code=1)
    typer.secho(f"✅ Проверка пройдена. Версия: {version}", fg=typer.colors.GREEN, bold=True)


@app.command()
def pack(
    root: Path = typer.Option(Path("."), "--root", "-r"),
    version: str | None = typer.Option(None, "--version", "-v"),
    bump_part: str = typer.Option("patch", "--bump"),
    note: str = typer.Option("", "--note", "-n"),
    commit: bool = typer.Option(True, "--commit/--no-commit"),
):
    """Упаковать: сгенерировать документы, поднять версию, закоммитить."""
    meta = load_meta(root)
    old, vpath = find_version(root)
    new = version or (bump(old, bump_part) if old else "1.0.0")

    if vpath and old and new != old:
        write_version(vpath, old, new)

    changelog_path = root / "CHANGELOG.md"
    changelog = changelog_path.read_text(encoding="utf-8") if changelog_path.exists() else ""
    if note:
        changelog = f"### [{new}] — 2026-12-21\n- {note}\n\n" + changelog
        changelog_path.write_text(changelog, encoding="utf-8")

    (root / "LICENSE").write_text(LICENSE_TEXT, encoding="utf-8")
    (root / ".gitignore").write_text(GITIGNORE_TEXT, encoding="utf-8")
    (root / "README.md").write_text(render_readme(meta, new, changelog), encoding="utf-8")
    (root / "TESTING.md").write_text(render_testing(meta, new), encoding="utf-8")

    typer.secho(f"Версия: {new}", fg=typer.colors.GREEN, bold=True)
    if commit:
        run(["git", "add", "."])
        run(["git", "commit", "-m", f"chore(release): v{new}"], check=False)
    typer.secho("Готово. Теперь: release ship", fg=typer.colors.CYAN, bold=True)


@app.command()
def ship(root: Path = typer.Option(Path("."), "--root", "-r")):
    """Опубликовать: git push + GitHub Release."""
    version, _ = find_version(root)
    if not version:
        typer.secho("Версия не найдена. Сначала pack.", fg=typer.colors.RED)
        raise typer.Exit(1)
    run(["git", "push", "origin", "HEAD"])
    tag_name = f"v{version}"
    run(["gh", "release", "create", tag_name, "--title", tag_name, "--generate-notes"], check=False)
    typer.secho(f"Опубликовано: {tag_name}", fg=typer.colors.GREEN, bold=True)


if __name__ == "__main__":
    app()
