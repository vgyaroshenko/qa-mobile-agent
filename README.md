# Mobile QA Agent

Автономный мобильный QA-агент (Android + iOS) на базе Claude Code: исследует приложение, проектирует тест-кейсы, пишет и гоняет Maestro-флоу, ретестит дефекты, прогоняет регрессию и готовит баг-репорты (с обязательным одобрением человека перед публикацией в Jira).

- **Управление устройством:** Maestro MCP
- **Задачи и баги:** Atlassian Rovo MCP (Jira)
- **Организация ролей:** Agent Skills (`.claude/skills/`)
- **Мозг и инварианты:** `CLAUDE.md`
- **План реализации / промпт для Claude Code:** `IMPLEMENTATION_PLAN.md`

## Быстрый старт
1. Установить Maestro CLI и поднять эмулятор/симулятор.
2. `cp .env.example .env` и заполнить значения.
3. Настроить MCP-серверы (`.mcp.json`) — см. `IMPLEMENTATION_PLAN.md`.
4. Открыть репозиторий в Claude Code и следовать `IMPLEMENTATION_PLAN.md`.

## Текущий этап
`BACKEND_AVAILABLE=false` — билд без бэкенда. Активны exploration + smoke/UI. Функциональные тест-кейсы откладываются до подключения бэкенда (см. инварианты в `CLAUDE.md`).
