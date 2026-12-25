### Быстрые команды
- Новый релиз с поднятием патч-версии (`1.0.0` → `1.0.1`):
  ```bash
  python -m release_check.cli pack --bump patch --note "Описание изменений"
  python -m release_check.cli ship

• Если добавили новые модули и нужно пересобрать release.toml заново:
удалите release.toml перед запуском pack.
• Если в корне проекта создать файл NOTES.md или папку screenshots/, их содержимое автоматически добавится в README.md.
