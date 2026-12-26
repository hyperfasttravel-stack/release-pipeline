## [1.3.0] — 2026-12-26

### Added
- AI-слой: кнопка «📋 Скопировать для ИИ» (профиль + сжатая вакансия + JSON-схема).
- `clean_vacancy_for_ai()` и `POST /api/clean-vacancy` — сжатие вакансии без «воды».
- Поле «Мой профиль» в UI, сохранение в `localStorage` (`hh_profile_v1`).
- Тесты `test_hh_ai.py` на сжатие вакансии и профиля (5 passed).

### Removed
- Мёртвые интеграции: DeepSeek, GigaChat OAuth, Cloud.ru.
- Кнопки «Оценить через ИИ» / «Отклик через ИИ» (заменены одной «Скопировать для ИИ»).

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
