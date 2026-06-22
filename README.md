# Mobile QA Agent

Автономний мобільний QA-агент (Android + iOS) на базі Claude Code: досліджує застосунок, проєктує тест-кейси, пише та запускає Maestro-флоу, ретестує дефекти, прогоняє регресію та готує баг-репорти — з обов'язковим схваленням людини перед публікацією в Jira.

**Стек:**
- [Claude Code](https://claude.ai/code) — мозок агента
- [Maestro](https://maestro.mobile.dev) — керування пристроєм і запуск флоу
- Jira (Atlassian) — трекінг задач і багів
- Python — CLI для Jira API (`scripts/jira_cli.py`)

---

## Встановлення

### 1. Клонувати репозиторій

```bash
git clone https://github.com/vgyaroshenko/qa-mobile-agent.git
cd qa-mobile-agent
```

### 2. Встановити Maestro CLI

```bash
curl -Ls "https://get.maestro.mobile.dev" | bash
```

Перевірити встановлення:

```bash
maestro --version
```

### 3. Встановити Python-залежності

Потрібен Python 3.9+.

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Налаштувати оточення

```bash
cp .env.example .env
```

Відкрити `.env` і заповнити:

| Змінна | Що заповнити |
|---|---|
| `APP_NAME` | Назва застосунку (використовується в артефактах) |
| `APP_VERSION` | Версія білду (для іменування теки зі знімками: `evidence/screenshots/{APP_VERSION}/`) |
| `APP_ID_ANDROID` | Bundle ID Android-застосунку (`com.example.app`) |
| `APP_ID_IOS` | Bundle ID iOS-застосунку |
| `MAESTRO_APP_FILE_ANDROID` | Шлях до APK у `builds/` |
| `MAESTRO_APP_FILE_IOS` | Шлях до `.app` або `.ipa` у `builds/` |
| `ANDROID_DEVICE_ID` | ID емулятора (`emulator-5554`) |
| `IOS_DEVICE_ID` | UDID симулятора або `BOOTED` |
| `JIRA_BASE_URL` | `https://yourcompany.atlassian.net` |
| `JIRA_EMAIL` | Email від Jira-акаунту |
| `JIRA_API_TOKEN` | [API-токен Atlassian](https://id.atlassian.com/manage-profile/security/api-tokens) |
| `JIRA_PROJECT_KEY` | Ключ проєкту в Jira (наприклад, `G0W`) |

> `BACKEND_AVAILABLE=false` — режим без бекенду: доступні exploration і smoke/UI.
> Перемкнути на `true`, коли бекенд підключений (розблоковує функціональні тест-кейси).

### 5. Підключити Maestro MCP у Claude Code

Файл `.mcp.json` вже налаштований. Переконайтеся, що `maestro` доступний у `$PATH`, і увімкніть MCP-сервер у Claude Code:

- **Через налаштування Claude Code:** Settings → MCP Servers → додати запис із `.mcp.json`
- **Або** через `~/.claude/settings.json`:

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

### 6. Покласти білд застосунку

```
builds/
  app-release.apk   ← Android
  app.app           ← iOS (симулятор) або app.ipa (пристрій)
```

Тека `builds/` у `.gitignore` — бінарники не потрапляють у репозиторій.

### 7. Додати testID від розробника (опціонально, але рекомендовано)

Якщо розробник надає реєстр testID елементів — покладіть файли в `dev-resources/`. Агент читає цю теку першою і пріоритизує testID з неї над будь-якими іншими селекторами.

Формат файлу довільний (зазвичай markdown-таблиця). Приклад: `dev-resources/TEST_KEYS.md`.

Вміст `dev-resources/` не потрапляє в git (але структура теки зберігається).

### 8. Запустити емулятор/симулятор

**Android:**
```bash
emulator -avd <avd_name>       # або запустити через Android Studio
adb devices                    # переконатись, що emulator-5554 видно
```

**iOS:**
```bash
open -a Simulator
# обрати потрібний пристрій і запустити
```

---

## Використання

Відкрити теку проєкту в Claude Code і запустити потрібну команду:

| Команда | Що робить |
|---|---|
| `/explore` | Досліджує новий білд: обходить усі екрани, робить знімки, проводить візуальний аудит, генерує smoke-флоу |
| `/ticket G0W-123` | Повний QA-цикл за тикетом Jira: тест-аналіз → флоу → прогін → баг-репорти |
| `/regression` | Прогоняє стабільний набір флоу з `flows/` |
| `/retest G0W-123` | Ретестує задокументований баг за Jira-ключем |
| `/visual` | Візуальний UI-аудит за поточними знімками |
| `/visual G0W-123` | Візуальний аудит екранів фічі з тикетом як оракулом |

**Рекомендований старт із новим застосунком:**

```
/explore
```

Агент обійде всі доступні екрани, зберере модель застосунку в `app-model/` і згенерує smoke-флоу в `flows/`.

---

## Структура проєкту

```
.
├── .env                  ← конфігурація (не в git)
├── .env.example          ← шаблон конфігурації
├── .mcp.json             ← конфіг MCP-сервера Maestro
├── CLAUDE.md             ← інструкції та інваріанти агента
├── .claude/
│   ├── rules/            ← детальний workflow агента
│   ├── skills/           ← спеціалізовані скіли (qa-analyst, qa-writer тощо)
│   └── commands/         ← slash-команди (/explore, /ticket, ...)
├── dev-resources/        ← testID-реєстр від розробника (не в git, але тека є)
├── app-model/            ← карта екранів і селекторів (генерується агентом, не в git)
├── test-cases/           ← тест-кейси (генеруються агентом, не в git)
├── flows/                ← Maestro YAML-флоу (генеруються агентом, не в git)
├── evidence/             ← знімки екрана, view-hierarchy, логи (не в git)
├── reports/              ← звіти прогонів (не в git)
├── bug-reports/          ← чернетки та опубліковані баг-репорти (не в git)
├── builds/               ← APK / .app / .ipa (не в git)
├── scripts/
│   └── jira_cli.py       ← CLI для роботи з Jira API
└── requirements.txt
```

---

## Баг-репорти

Агент **ніколи не публікує баги автоматично**. Сценарій:

1. Агент знаходить дефект і створює чернетку в `bug-reports/drafts/`.
2. Показує чернетку користувачу.
3. Публікує в Jira **тільки після явного «схвалюю»** у поточній сесії.

Ця поведінка зафіксована в `CLAUDE.md` і не залежить від значення `BUG_PUBLISH_MODE`.
