---
name: jira-integration
description: Знання про роботу з Jira — читання тикетів (fetch, acceptance criteria) і публікація багів після схвалення. Використовувати, коли потрібно взяти задачу в роботу, отримати acceptance criteria або (лише після схвалення) створити баг у Jira.
---

# Jira Integration

Усі Jira-операції виконуються через `scripts/jira_cli.py` — мінімальний CLI, вбудований у цей репозиторій. Жодних зовнішніх залежностей, крім `requests` і `python-dotenv` (див. `requirements.txt`).

Credentials читаються з `.env` у корені репозиторію: `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`.

## Початкове налаштування (один раз)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

## Читання тикета

```bash
.venv/bin/python scripts/jira_cli.py fetch G0W-123
```

Вивід містить: `KEY`, `TYPE`, `STATUS`, `TITLE`, `REPORTER`, `REPORTER_ID`, `DESCRIPTION`, `ACCEPTANCE_CRITERIA`, `COMMENTS`.

`ACCEPTANCE_CRITERIA` — це **оракул** для `qa-analyst` і `qa-reporter`. Якщо поле порожнє (`Не вказано`) — AC не заповнені в Jira; використовувати `DESCRIPTION` як оракул.

> AC читається з `customfield_10016`. Якщо для проєкту G0W це поле інше — AC буде порожнім.

## Створення бага (лише після явного схвалення користувача)

Мова для проєкту G0W: `--lang RU` (відповідає `ARTIFACT_LANG=ru`). Змінити відповідно до `ARTIFACT_LANG` у `.env`.

```bash
.venv/bin/python scripts/jira_cli.py new-bug \
  --title "Короткий заголовок до 80 символів" \
  --lang RU \
  --project G0W << 'EOF'
##ENV##
Платформа: Android / iOS
Версія білду: <...>
Пристрій: <...>

##DESC##
Опис проблеми.

##STEPS##
1. Крок перший
2. Крок другий

##EXPECTED##
- Очікуваний результат

##ACTUAL##
- Фактичний результат

##ADDITIONAL##
Знімок: evidence/screenshots/...
View hierarchy: evidence/hierarchy/...
EOF
```

Команда виведе ключ створеного бага (`G0W-NNN`) і посилання.

> Зв'язування з вихідним тикетом: прапор `--related` не передбачений у jira_cli.py. Зв'язок "Relates to" проставляється вручну в Jira після публікації.

## Прикріплення доказів

```bash
.venv/bin/python scripts/jira_cli.py attach G0W-456 evidence/screenshots/screen.png
```

## Додавання коментаря

```bash
.venv/bin/python scripts/jira_cli.py comment G0W-456 << 'EOF'
Текст коментаря
EOF
```

## Бар'єр запису

Операції запису (`new-bug`, `attach`, `comment`) виконувати ЛИШЕ після явного «так» від користувача в поточній сесії. Автопублікації немає. `BUG_PUBLISH_MODE` обов'язково `manual_approval`.
