# release-pipeline

CLI-инструмент для упаковки и публикации релизов: проверка файлов, версионирование, pre-commit, GitHub Release.

## Стек

- Python 3.15
- Typer
- pre-commit
- gitleaks
- GitHub CLI

## Функционал

- Проверка обязательных файлов (README, TESTING, LICENSE, .gitignore)
- Автоподъём версии по SemVer
- Генерация Changelog
- pre-commit + gitleaks
- Публикация релиза через gh

## Установка и запуск

```bash
pip install -e .
pre-commit install
gh auth login

### [1.0.3] — 2026-12-21
- Полный LICENSE и правки Markdown

### [1.0.2] — 2026-12-21
- Первый автоматический релиз


## Лицензия

MIT — см. [LICENSE](./LICENSE). Подробности тестирования — в [TESTING.md](./TESTING.md).
