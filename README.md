![Tests](https://github.com/hyperfasttravel-stack/release-pipeline/actions/workflows/tests.yml/badge.svg)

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

## Ограничения

- **AI-скоринг через API из РФ невозможен без прокси/карты**: DeepSeek (платно), GigaChat (порт 9443 режется), Cloud.ru (платно), OpenRouter/Groq/Gemini (блок по региону).
- Встроенный iframe-чат невозможен: DeepSeek и Qwen блокируют встраивание.
- Рабочий сценарий: кнопка **«📋 Скопировать для ИИ»** → вставка промпта в браузерный чат.
- hh.ru RSS периодически отвечает таймаутом — повторить запрос.

## Установка и запуск

```bash
pip install -e .
pre-commit install
gh auth login
```

## Использование

```bash
release-pipeline check .
release-pipeline pack . --note "Что изменилось"
release-pipeline ship .
```

## Полезные команды и заметки

### Быстрые команды
- Новый релиз с поднятием патч-версии (`1.0.0` → `1.0.1`):
  ```bash
  python -m release_check.cli pack --bump patch --note "Описание изменений"
  python -m release_check.cli ship

• Если добавили новые модули и нужно пересобрать release.toml заново:
удалите release.toml перед запуском pack.
• Если в корне проекта создать файл NOTES.md или папку screenshots/, их содержимое автоматически добавится в README.md.

## Changelog

### [1.2.0] — 2026-12-25
- feat: автоподстановка NOTES.md, screenshots/ и автоповтор git push

### [1.1.1] — 2026-12-21
- docs: badges, CHANGELOG link, all checks

### [1.1.0] — 2026-12-21
- tests, CI, README examples

### [1.0.4] — 2026-12-21
- fix: markdown blocks and full LICENSE

### [1.0.3] — 2026-12-21
- Полный LICENSE и правки Markdown

### [1.0.2] — 2026-12-21
- Первый автоматический релиз


Полный список — в [CHANGELOG.md](./CHANGELOG.md).

## Лицензия

MIT — см. [LICENSE](./LICENSE). Подробности — в [TESTING.md](./TESTING.md).
