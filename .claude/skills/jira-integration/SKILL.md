---
name: jira-integration
description: Знание о работе с Jira — чтение тикетов (fetch, acceptance criteria) и публикация багов по одобрению. Использовать, когда нужно взять задачу в работу, получить acceptance criteria или (только после одобрения) создать баг в Jira.
---

# Jira Integration

Все Jira-операции выполняются через `scripts/jira_cli.py` — минимальный CLI, встроенный в этот репозиторий. Никаких внешних зависимостей кроме `requests` и `python-dotenv` (см. `requirements.txt`).

Credentials читаются из `.env` в корне репозитория: `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`.

## Первичная настройка (один раз)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

## Чтение тикета

```bash
.venv/bin/.venv/bin/python scripts/jira_cli.py fetch G0W-123
```

Вывод содержит: `KEY`, `TYPE`, `STATUS`, `TITLE`, `REPORTER`, `REPORTER_ID`, `DESCRIPTION`, `ACCEPTANCE_CRITERIA`, `COMMENTS`.

`ACCEPTANCE_CRITERIA` — это **оракул** для `qa-analyst` и `qa-reporter`. Если поле пустое (`Не указано`) — AC не заполнены в Jira; использовать `DESCRIPTION` как оракул.

> AC читается из `customfield_10016`. Если для проекта G0W это поле другое — AC будет пустым.

## Создание бага (только после явного одобрения пользователя)

Язык для проекта G0W: `--lang RU` (соответствует `ARTIFACT_LANG=ru`).

```bash
.venv/bin/python scripts/jira_cli.py new-bug \
  --title "Краткий заголовок до 80 символов" \
  --lang RU \
  --project G0W << 'EOF'
##ENV##
Платформа: Android / iOS
Версия билда: <...>
Устройство: <...>

##DESC##
Описание проблемы.

##STEPS##
1. Шаг первый
2. Шаг второй

##EXPECTED##
- Ожидаемый результат

##ACTUAL##
- Фактический результат

##ADDITIONAL##
Скриншот: evidence/screenshots/...
View hierarchy: evidence/hierarchy/...
EOF
```

Команда выведет ключ созданного бага (`G0W-NNN`) и ссылку.

> Связывание с исходным тикетом: флаг `--related` не предусмотрен в jira_cli.py. Связь "Relates to" проставляется вручную в Jira после публикации.

## Прикрепление доказательств

```bash
.venv/bin/python scripts/jira_cli.py attach G0W-456 evidence/screenshots/screen.png
```

## Добавление комментария

```bash
.venv/bin/python scripts/jira_cli.py comment G0W-456 << 'EOF'
Текст комментария
EOF
```

## Барьер записи

Операции записи (`new-bug`, `attach`, `comment`) выполнять ТОЛЬКО после явного «да» от пользователя в текущей сессии. Автопубликации нет. `BUG_PUBLISH_MODE` обязан быть `manual_approval`.
