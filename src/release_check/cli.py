from datetime import date
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import typer
import time

app = typer.Typer(help="Упаковка и публикация релиза")

REQUIRED_FILES = ["README.md", "TESTING.md", "LICENSE", ".gitignore"]

LICENSE_TEXT = """MIT License

Copyright (c) 2026 Fast Travel

Permission is hereby granted, to any person obtaining a copy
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
config.yaml
inbox/
logs/
.venv/
.pytest_cache/
*.zip
*.exe
media/
staticfiles/
.env
*.log
*.egg-info/
"""

WORKFLOW_YML = """name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip pytest
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
          if [ -f pyproject.toml ]; then pip install .; fi
      - name: Run tests
        env:
          PYTHONPATH: src:.
        run: python -m pytest -v
"""

VERSION_PATTERNS = [
    r"__version__\s*=\s*['\"]([^'\"]+)['\"]",
    r'version\s*=\s*"([^"]+)"',
    r'"version"\s*:\s*"([^"]+)"',
    r"@version\s+([^\s]+)",
]

VERSION_FILES = [
    "pyproject.toml",
    "release.toml",
    "src/release_check/__init__.py",
    "config/__init__.py",
    "manifest.json",
]


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    typer.echo(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, check=check)


def auto_discover_meta(root: Path) -> dict:
    root = root.resolve()
    name = root.name
    description = f"Проект {name}"
    stack = ["Python 3.12+"]
    features = []
    repo_url = "/".join(["https:/", "github.com", "hyperfasttravel-stack", f"{name}.git"])
    install = [f"git clone {repo_url}", f"cd {name}"]
    usage = []

    req_file = root / "requirements.txt"
    if req_file.exists():
        deps = [
            re.split(r"[=<>!~]", line.strip())[0]
            for line in req_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        stack.extend(deps)

    if (root / "config.example.yaml").exists():
        install.append("copy config.example.yaml config.yaml")
        features.append("Конфигурация через YAML и переменные окружения")

    if (root / "install.bat").exists():
        install.append("install.bat")
        features.append("Автоматическая установка зависимостей и автозапуск (install.bat)")
    elif req_file.exists():
        install.append("pip install -r requirements.txt")
    elif (root / "pyproject.toml").exists():
        install.append("pip install -e .")

    for py_file in sorted(root.rglob("*.py")):
        rel = py_file.relative_to(root).as_posix()
        if any(part.startswith(".") or part in ("venv", ".venv", "__pycache__", "tests") for part in py_file.parts):
            continue
        text = py_file.read_text(encoding="utf-8", errors="ignore")
        doc_match = re.match(r'^\s*(?:"""|\'\'\')(.*?)(?:"""|\'\'\')', text, re.S)
        if doc_match and description == f"Проект {name}":
            description = doc_match.group(1).strip().splitlines()[0]
        if 'if __name__ == "__main__":' in text or "if __name__ == '__main__':" in text:
            mod = rel[:-3].replace("/", ".")
            usage.append(f"python -m {mod}")
        features.append(f"Модуль `{rel}`")

    if (root / "tests").exists():
        stack.append("pytest")
        usage.append("python -m pytest -v")
        features.append("Автоматическое тестирование (pytest)")

    if not features:
        features.append("Базовый функционал проекта")
    if not usage:
        usage.append("python main.py")

    return {
        "project": {
            "name": name,
            "description": description,
            "stack": list(dict.fromkeys(stack)),
            "features": features[:10],
            "checked": features[:10],
            "install": install,
            "usage": list(dict.fromkeys(usage)),
        }
    }
def save_meta_toml(path: Path, meta: dict) -> None:
    p = meta["project"]
    def fmt_list(items: list[str]) -> str:
        if not items:
            return "[]"
        inner = ",\n".join(f'    "{x.replace(chr(34), chr(39))}"' for x in items)
        return f"[\n{inner},\n]"

    content = (
        f"[project]\n"
        f'name = "{p["name"]}"\n'
        f'description = "{p["description"].replace(chr(34), chr(39))}"\n'
        f"stack = {fmt_list(p['stack'])}\n"
        f"features = {fmt_list(p['features'])}\n"
        f"checked = {fmt_list(p['checked'])}\n"
        f"install = {fmt_list(p['install'])}\n"
        f"usage = {fmt_list(p['usage'])}\n"
    )
    path.write_text(content, encoding="utf-8")


def load_meta(root: Path) -> dict:
    path = root / "release.toml"
    if path.exists():
        with path.open("rb") as f:
            data = tomllib.load(f)
        if data.get("project", {}).get("description"):
            return data
    meta = auto_discover_meta(root)
    save_meta_toml(path, meta)
    return meta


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
    text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def render_readme(meta: dict, version: str, changelog: str, root: Path | None = None) -> str:
    p = meta.get("project", {})
    repo_name = p.get("name", "release-pipeline")
    stack = "\n".join(f"- {s}" for s in p.get("stack", []))
    features = "\n".join(f"- {f}" for f in p.get("features", []))
    install = "\n".join(p.get("install", []))
    usage = "\n".join(p.get("usage", []))

    extra_blocks = ""
    if root:
        notes_file = root / "NOTES.md"
        if notes_file.exists():
            notes_text = notes_file.read_text(encoding="utf-8").strip()
            if notes_text:
                extra_blocks += f"\n\n## Полезные команды и заметки\n\n{notes_text}"

        shots_dir = root / "screenshots"
        if shots_dir.is_dir():
            imgs = sorted(
                f for f in shots_dir.iterdir()
                if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif")
            )
            if imgs:
                shot_lines = "\n".join(f"![{img.stem}](screenshots/{img.name})" for img in imgs)
                extra_blocks += f"\n\n## Скриншоты\n\n{shot_lines}"

    badge_url = "/".join([
        "https:/", "github.com", "hyperfasttravel-stack",
        repo_name, "actions/workflows/tests.yml/badge.svg",
    ])
    return (
        f"![Tests]({badge_url})\n\n"
        f"# {repo_name}\n\n"
        f"{p.get('description', '')}\n\n"
        f"## Стек\n\n{stack}\n\n"
        f"## Функционал\n\n{features}\n\n"
        f"## Установка и запуск\n\n```bash\n{install}\n```\n\n"
        f"## Использование\n\n```bash\n{usage}\n```{extra_blocks}\n\n"
        f"## Changelog\n\n{changelog}\n\nПолный список — в [CHANGELOG.md](./CHANGELOG.md).\n\n"
        f"## Лицензия\n\nMIT — см. [LICENSE](./LICENSE). Подробности — в [TESTING.md](./TESTING.md).\n"
    )


def render_testing(meta: dict, version: str, today: str | None = None) -> str:
    today = today or date.today().isoformat()
    p = meta.get("project", {})
    checked = set(p.get("checked", []))
    features = "\n".join(
        f"- [{'x' if f in checked else ' '}] {f}" for f in p.get("features", [])
    )
    return (
        f"# Testing Notes — {p.get('name', 'Проект')}\n\n"
        f"**Версия:** {version}  \n"
        f"**Дата:** {today}\n\n"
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
    """Упаковать: авто-анализ проекта, тесты, документы, версия, коммит."""
    today = date.today().isoformat()
    meta = load_meta(root)
    old, vpath = find_version(root)
    new = version or (bump(old, bump_part) if old else "1.0.0")

    if vpath and old and new != old:
        write_version(vpath, old, new)
    elif not vpath:
        (root / "pyproject.toml").write_text(
            f'[project]\nname = "{meta["project"]["name"]}"\nversion = "{new}"\n',
            encoding="utf-8",
        )

    if (root / "tests").exists():
        run([sys.executable, "-m", "pytest", "-v"])
        wf_dir = root / ".github" / "workflows"
        wf_dir.mkdir(parents=True, exist_ok=True)
        (wf_dir / "tests.yml").write_text(WORKFLOW_YML.rstrip() + "\n", encoding="utf-8")

    changelog_path = root / "CHANGELOG.md"
    changelog = changelog_path.read_text(encoding="utf-8") if changelog_path.exists() else ""
    if note:
        changelog = f"### [{new}] — {today}\n- {note}\n\n" + changelog
    if changelog:
        changelog_path.write_text(changelog.rstrip() + "\n", encoding="utf-8")

    (root / "LICENSE").write_text(LICENSE_TEXT.rstrip() + "\n", encoding="utf-8")
    (root / ".gitignore").write_text(GITIGNORE_TEXT.rstrip() + "\n", encoding="utf-8")
    (root / "README.md").write_text(render_readme(meta, new, changelog, root=root).rstrip() + "\n", encoding="utf-8")
    (root / "TESTING.md").write_text(render_testing(meta, new, today).rstrip() + "\n", encoding="utf-8")

    typer.secho(f"Версия: {new}", fg=typer.colors.GREEN, bold=True)
    if commit:
        run(["git", "add", "."])
        res = run(["git", "commit", "-m", f"chore(release): v{new}"], check=False)
        if res.returncode != 0:
            run(["git", "add", "."])
            run(["git", "commit", "-m", f"chore(release): v{new}"], check=False)
    typer.secho("Готово. Теперь: release-pipeline ship", fg=typer.colors.CYAN, bold=True)

@app.command()
def ship(root: Path = typer.Option(Path("."), "--root", "-r")):
    """Опубликовать: git push + GitHub Release."""
    version, _ = find_version(root)
    if not version:
        typer.secho("Версия не найдена. Сначала pack.", fg=typer.colors.RED)
        raise typer.Exit(1)

    branch_res = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
    )
    branch = (branch_res.stdout or "").strip()
    target_ref = f"HEAD:{branch}" if branch and branch != "HEAD" else "HEAD:main"

    for attempt in range(1, 4):
        res = run(["git", "push", "origin", target_ref], check=False)
        if res.returncode == 0:
            break
        typer.secho(f"⚠️ Повторная попытка push ({attempt}/3) через 5 сек...", fg=typer.colors.YELLOW)
        time.sleep(5)
    else:
        raise typer.Exit(1)

    tag_name = f"v{version}"
    run(["gh", "release", "create", tag_name, "--title", tag_name, "--generate-notes"], check=False)
    typer.secho(f"Опубликовано: {tag_name}", fg=typer.colors.GREEN, bold=True)

if __name__ == "__main__":
    app()
