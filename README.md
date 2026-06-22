# Mobile QA Agent

Автономный мобильный QA-агент (Android + iOS) на базе Claude Code: исследует приложение, проектирует тест-кейсы, пишет и гоняет Maestro-флоу, ретестит дефекты, прогоняет регрессию и готовит баг-репорты с обязательным одобрением человека перед публикацией в Jira.

**Стек:**
- [Claude Code](https://claude.ai/code) — мозг агента
- [Maestro](https://maestro.mobile.dev) — управление устройством и запуск флоу
- Jira (Atlassian) — трекинг задач и багов
- Python — CLI для Jira API (`scripts/jira_cli.py`)

---

## Установка

### 1. Клонировать репозиторий

```bash
git clone https://github.com/vgyaroshenko/qa-mobile-agent.git
cd qa-mobile-agent
```

### 2. Установить Maestro CLI

```bash
curl -Ls "https://get.maestro.mobile.dev" | bash
```

Проверить установку:

```bash
maestro --version
```

### 3. Установить Python-зависимости

Нужен Python 3.9+.

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Настроить окружение

```bash
cp .env.example .env
```

Открыть `.env` и заполнить:

| Переменная | Что заполнить |
|---|---|
| `APP_NAME` | Название приложения (используется в артефактах) |
| `APP_VERSION` | Версия билда (для именования папки скриншотов) |
| `APP_ID_ANDROID` | Bundle ID Android-приложения (`com.example.app`) |
| `APP_ID_IOS` | Bundle ID iOS-приложения |
| `MAESTRO_APP_FILE_ANDROID` | Путь к APK в `builds/` |
| `MAESTRO_APP_FILE_IOS` | Путь к `.app` или `.ipa` в `builds/` |
| `ANDROID_DEVICE_ID` | ID эмулятора (`emulator-5554`) |
| `IOS_DEVICE_ID` | UDID симулятора или `BOOTED` |
| `JIRA_BASE_URL` | `https://yourcompany.atlassian.net` |
| `JIRA_EMAIL` | Email от Jira-аккаунта |
| `JIRA_API_TOKEN` | [API-токен Atlassian](https://id.atlassian.com/manage-profile/security/api-tokens) |
| `JIRA_PROJECT_KEY` | Ключ проекта в Jira (например, `G0W`) |

> `BACKEND_AVAILABLE=false` — режим без бэкенда: доступны exploration и smoke/UI.
> Переключить в `true` когда бэкенд подключён (разблокирует функциональные тест-кейсы).

### 5. Подключить Maestro MCP в Claude Code

Файл `.mcp.json` уже настроен. Убедитесь, что `maestro` доступен в `$PATH`, и включите MCP-сервер в Claude Code:

- **Через настройки Claude Code:** Settings → MCP Servers → добавить запись из `.mcp.json`
- **Или** через `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "maestro": {
      "command": "maestro",
      "args": ["mcp"]
    }
  }
}
```

### 6. Положить билд приложения

```
builds/
  app-release.apk   ← Android
  app.app           ← iOS (симулятор) или app.ipa (устройство)
```

Папка `builds/` в `.gitignore` — бинарники не попадают в репозиторий.

### 7. Запустить эмулятор/симулятор

**Android:**
```bash
emulator -avd <avd_name>       # или запустить через Android Studio
adb devices                    # убедиться, что emulator-5554 виден
```

**iOS:**
```bash
open -a Simulator
# выбрать нужное устройство и запустить
```

---

## Использование

Открыть папку проекта в Claude Code и запустить нужную команду:

| Команда | Что делает |
|---|---|
| `/explore` | Исследует новый билд: обходит все экраны, делает скриншоты, проводит визуальный аудит, генерирует smoke-флоу |
| `/ticket G0W-123` | Полный QA-цикл по тикету Jira: тест-анализ → флоу → прогон → баг-репорты |
| `/regression` | Прогоняет стабильный набор флоу из `flows/` |
| `/retest G0W-123` | Ретестирует задокументированный баг по Jira-ключу |
| `/visual` | Визуальный UI-аудит по текущим скриншотам |
| `/visual G0W-123` | Визуальный аудит экранов фичи с тикетом как оракулом |

**Рекомендуемый старт с новым приложением:**

```
/explore
```

Агент обойдёт все доступные экраны, соберёт модель приложения в `app-model/` и сгенерирует smoke-флоу в `flows/`.

---

## Структура проекта

```
.
├── .env                  ← конфигурация (не в git)
├── .env.example          ← шаблон конфигурации
├── .mcp.json             ← конфиг MCP-сервера Maestro
├── CLAUDE.md             ← инструкции и инварианты агента
├── .claude/
│   ├── rules/            ← детальный workflow агента
│   ├── skills/           ← специализированные скилы (qa-analyst, qa-writer и др.)
│   └── commands/         ← slash-команды (/explore, /ticket, ...)
├── dev-resources/        ← testID-реестр от разработчика (не в git)
├── app-model/            ← карта экранов и селекторов (генерируется агентом, не в git)
├── test-cases/           ← тест-кейсы (генерируются агентом, не в git)
├── flows/                ← Maestro YAML-флоу (генерируются агентом, не в git)
├── evidence/             ← скриншоты, view-hierarchy, логи (не в git)
├── reports/              ← отчёты прогонов (не в git)
├── bug-reports/          ← черновики и опубликованные баг-репорты (не в git)
├── builds/               ← APK / .app / .ipa (не в git)
├── scripts/
│   └── jira_cli.py       ← CLI для работы с Jira API
└── requirements.txt
```

---

## Баг-репорты

Агент **никогда не публикует баги автоматически**. Сценарий:

1. Агент находит дефект и создаёт черновик в `bug-reports/drafts/`.
2. Показывает черновик пользователю.
3. Публикует в Jira **только после явного «одобряю»** в текущей сессии.

Это поведение зафиксировано в `CLAUDE.md` и не зависит от значения `BUG_PUBLISH_MODE`.
