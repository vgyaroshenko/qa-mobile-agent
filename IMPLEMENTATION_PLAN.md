# План розгортання: Mobile QA Agent

Інструкція для Claude Code з розгортання та валідації автономного мобільного QA-агента. Назва застосунку та параметри середовища задаються в `.env` (`APP_NAME` тощо) — агент не прив'язаний до конкретного проєкту. Виконуй етапи по порядку.

---

## 1. Що це і з чого складається

QA-агент — це Claude Code, запущений у цьому репозиторії, з мозком `CLAUDE.md` і набором Agent Skills у `.claude/skills/`. Окремої «програми-агента» немає: роль виконують скіли, які Claude підключає за описами.

Принцип організації: **ролі = скіли**. Метадані (name + description) всіх скілів завантажуються в системний промпт на старті, а тіло SKILL.md і вкладені файли читаються за потреби — тому тримати багато скілів дешево по контексту.

Інструментальний шар: **Maestro MCP** (керування пристроєм, флоу) і **Jira** (через `scripts/jira_cli.py`). Агент пише саме YAML-флоу Maestro, тому що це детерміновані переиспользовані артефакти: регресія та ретести запускаються стабільно без участі LLM.

## 2. Структура репозиторію

```
qa-mobile-agent/
├── CLAUDE.md                  # мозок: робочий процес і жорсткі інваріанти (завантажується завжди)
├── IMPLEMENTATION_PLAN.md     # цей файл
├── README.md
├── .env.example               # шаблон конфігурації (ARTIFACT_LANG, платформи, гейти, Jira)
├── .mcp.json                  # MCP-сервери проєкту (maestro)
├── .gitignore
├── .claude/
│   ├── rules/
│   │   └── qa-workflow.md     # детальний опис пайплайнів, команд, конвенцій іменування
│   └── skills/                # ролі як Agent Skills
│       ├── qa-orchestrator/SKILL.md     # точка входу, маршрутизація пайплайнів
│       ├── qa-analyst/
│       │   ├── SKILL.md                 # дослідження + тест-аналіз (context: fork)
│       │   └── references/mobile-test-heuristics.md
│       ├── qa-writer/
│       │   ├── SKILL.md                 # тест-кейси + Maestro-флоу
│       │   └── templates/test-case.md
│       ├── qa-runner/SKILL.md           # прогін флоу + збір доказів (context: fork)
│       ├── qa-reviewer/SKILL.md         # тріаж падінь, гейт якості
│       ├── qa-reporter/
│       │   ├── SKILL.md                 # чернетки багів + публікація після схвалення
│       │   └── templates/bug-report.md
│       ├── jira-integration/SKILL.md    # знання про Jira через scripts/jira_cli.py
│       └── maestro-flows/SKILL.md       # синтаксис і конвенції Maestro-флоу
├── flows/                     # Maestro YAML — регресійний набір
│   ├── common/                # переиспользовані підфлоу (launch, login, переходи)
│   ├── android/
│   └── ios/
├── test-cases/                # людиночитані тест-кейси (мова = ARTIFACT_LANG)
├── app-model/                 # результат дослідження
│   ├── navigation-map.md      # граф навігації
│   ├── selectors.md           # реєстр селекторів
│   └── screens/               # по екрану на файл
├── dev-resources/             # testID-реєстр від розробника (не в git)
├── evidence/                  # докази прогонів
│   ├── screenshots/
│   ├── hierarchy/
│   └── logs/
├── bug-reports/
│   ├── drafts/                # чернетки (до схвалення)
│   └── published/             # опубліковані (після схвалення, з ключем Jira)
├── reports/                   # звіти про прогони та регресію
├── scripts/
│   ├── run-regression.sh
│   └── run-ticket.sh
└── builds/                    # APK/APP збірки (у .gitignore)
```

## 3. Конвейєри (workflow)

Вхід завжди через `qa-orchestrator`, який класифікує запит:

- **Exploration** (початковий етап): `qa-analyst` (mapping) → `qa-visual` (UI-аудит) → `qa-writer` (smoke/UI-чеклист + каркасні флоу) → `qa-reviewer` → `qa-reporter` (чернетки візуальних дефектів).
- **Feature** (за тикетом, потребує `BACKEND_AVAILABLE=true`): `qa-analyst` (ticket-driven, читає тикет) → `qa-writer` → `qa-runner` → `qa-reviewer` → `qa-reporter` (чернетка).
- **Regression**: `qa-runner` → `qa-reviewer` → `qa-reporter` за підтвердженими дефектами.
- **Retest**: цільовий прогін флоу за закритим багом + суміжні → звіт.

Замкнений цикл якості: `qa-reviewer` відбраковує нестабільні тести (повернення в `qa-writer`) і допускає флоу в регресію; баги створюються лише за дефектами застосунку.

## 4. Жорсткі інваріанти (не порушувати)

1. **Оракул — тикет Jira**, не застосунок. Без тикета — лише об'єктивні дефекти.
2. **Публікація бага лише після явного схвалення користувача.** Агент створює чернетку в `bug-reports/drafts/`, показує її і публікує в Jira лише за командою. Автопублікації немає.
3. **Баг створюється, лише якщо причина падіння — застосунок** (вердикт `qa-reviewer`), а не тест/флака.
4. **Мова артефактів — `ARTIFACT_LANG`**; код флоу — англійська.
5. При `BACKEND_AVAILABLE=false` функціональна коректність не стверджується.

## 5. Етапи налаштування

**Крок 1. Оточення пристроїв.**
- Встановити Maestro CLI (`curl -Ls "https://get.maestro.mobile.dev" | bash`), перевірити `maestro --version`.
- Підготувати Android-емулятор у Android Studio або запустити наявний.
- Підготувати iOS-симулятор (Xcode → Simulator).
- Покласти збірку застосунку в `builds/` і заповнити `APP_ID_ANDROID`/`APP_ID_IOS` у `.env`.

**Крок 2. Конфігурація.**
- Скопіювати `.env.example` → `.env` і заповнити всі змінні (див. README → Крок 4).
- Перевірити `ARTIFACT_LANG`, `APP_NAME`, `JIRA_PROJECT_KEY`.

**Крок 3. Інтеграції.**
- Підключити Maestro MCP у Claude Code (`.mcp.json` вже готовий — перевірити через `list_devices`).
- Налаштувати Jira: заповнити `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` у `.env`; перевірити через `.venv/bin/python scripts/jira_cli.py fetch <KEY>`.

**Крок 4. Додати testID від розробника (якщо є).**
- Покласти реєстр testID у `dev-resources/` (наприклад `TEST_KEYS.md`).
- Агент читає цю теку першою перед будь-якою роботою з селекторами.

**Крок 5. Валідація скілів (на реальному білді).**
- `qa-analyst` (Exploration): запустити `/explore`, перевірити що `app-model/` і `evidence/screenshots/` заповнились.
- `qa-writer`: перевірити що флоу в `flows/` синтаксично валідні (`check_flow_syntax`).
- `qa-runner`: прогнати smoke-набір, переконатись що звіт пишеться в `reports/`.
- `qa-reviewer`: переконатись що нестабільний тест класифікується як проблема тесту, а не баг.
- `qa-reporter`: переконатись що чернетка створюється, але публікація вимагає явного схвалення.

**Крок 6. Тригери.**
- Ручний запуск: `scripts/run-ticket.sh <KEY>` і `scripts/run-regression.sh`.
- Cron — обгортка над тими самими скриптами; розклад налаштовується окремо на хості.

## 6. Критерії готовності (acceptance)

- [ ] `maestro` MCP підключений; `list_devices` працює.
- [ ] Jira: `scripts/jira_cli.py fetch <KEY>` повертає дані.
- [ ] Exploration будує `app-model/` і кладе знімки в `evidence/screenshots/`.
- [ ] `qa-writer` генерує синтаксично валідні smoke/UI-флоу під Android та iOS.
- [ ] `qa-runner` прогоняє smoke-набір і пише звіт із доказами.
- [ ] `qa-reviewer` коректно відрізняє проблему тесту від дефекту застосунку.
- [ ] `qa-reporter` НЕ публікує баг без явного схвалення; чернетка коректна і мовою `ARTIFACT_LANG`.

## 7. Коли підключать бекенд

- Перемкнути `BACKEND_AVAILABLE=true` у `.env`.
- `qa-analyst` переходить у ticket-driven: тикет = оракул, сценарії трасуються на acceptance criteria.
- `qa-writer` пише повноцінні функціональні тест-кейси та флоу; smoke-флоу з Exploration переиспользовуються як підфлоу.
- Вмикаються Feature/Regression/Retest у повному обсязі.
