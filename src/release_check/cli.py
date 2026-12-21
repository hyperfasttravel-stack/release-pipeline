from pathlib import Path
import re
import subprocess
import typer

app = typer.Typer(help="Упаковка и публикация релиза")

REQUIRED_FILES = ["README.md", "TESTING.md", "LICENSE", ".gitignore"]

TEMPLATES = {
    "README.md": "# Проект\n\n## Установка и запуск\n\n```bash\npip install -r requirements.txt\n```\n\n## Changelog\n\n",
    "TESTING.md": "# Testing Notes\n\n**Версия:** 1.0.0  \n**Дата:** 2026-12-21\n\n## Что проверялось\n- [ ] ...\n",
    "LICENSE": "MIT License\n\nCopyright (c) 2026 Fast Travel\n\nPermission is hereby granted, free of charge...\n",
    ".gitignore": "__pycache__/\n*.py[cod]\n*.sqlite3\ndb.sqlite3\nmedia/\nstaticfiles/\n.env\n*.log\n",
}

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


@app.command()
def check(
    root: Path = typer.Option(Path("."), "--root", "-r"),
):
    """Только проверка (без изменений) — для pre-commit."""
    errors = []
    for name in REQUIRED_FILES:
        if not (root / name).exists():
            errors.append(f"Нет обязательного файла: {name}")
    version, _ = find_version(root)
    if not version:
        errors.append("Не найдена версия (__version__, manifest.json, @version)")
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
    """Упаковать проект: файлы, версия, Changelog, коммит."""
    created = []
    for name in REQUIRED_FILES:
        p = root / name
        if not p.exists():
            p.write_text(TEMPLATES[name], encoding="utf-8")
            created.append(name)

    old, vpath = find_version(root)
    if version:
        new = version
    elif old:
        new = bump(old, bump_part)
    else:
        new = "1.0.0"

    if vpath and old and new != old:
        write_version(vpath, old, new)
    elif vpath and not old:
        vpath.write_text(f'__version__ = "{new}"\n', encoding="utf-8")

    readme = root / "README.md"
    if readme.exists() and note:
        text = readme.read_text(encoding="utf-8")
        block = f"\n### [{new}] — 2026-12-21\n- {note}\n"
        if "## Changelog" in text:
            text = text.replace("## Changelog\n", "## Changelog\n" + block, 1)
        else:
            text += "\n## Changelog\n" + block
        readme.write_text(text, encoding="utf-8")

    typer.secho(f"Версия: {new}", fg=typer.colors.GREEN, bold=True)
    if created:
        typer.secho(f"Созданы файлы: {', '.join(created)}", fg=typer.colors.YELLOW)

    if commit:
        run(["git", "add", "."])
        run(["git", "commit", "-m", f"chore(release): v{new}"], check=False)

    typer.secho("Готово. Теперь: release ship", fg=typer.colors.CYAN, bold=True)


@app.command()
def ship(
    root: Path = typer.Option(Path("."), "--root", "-r"),
    tag: bool = typer.Option(True, "--tag/--no-tag"),
):
    """Опубликовать: git push + GitHub Release."""
    version, _ = find_version(root)
    if not version:
        typer.secho("Версия не найдена. Сначала release pack.", fg=typer.colors.RED)
        raise typer.Exit(1)

    run(["git", "push", "origin", "HEAD"])

    if tag:
        tag_name = f"v{version}"
        run(["gh", "release", "create", tag_name, "--title", f"{tag_name}", "--generate-notes"], check=False)

    typer.secho(f"Опубликовано: v{version}", fg=typer.colors.GREEN, bold=True)


if __name__ == "__main__":
    app()
