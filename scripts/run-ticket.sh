#!/usr/bin/env bash
# Взять тикет Jira в работу. Использование: ./scripts/run-ticket.sh WS-123
set -euo pipefail
cd "$(dirname "$0")/.."
TICKET="${1:?Укажите ключ тикета, напр. WS-123}"
claude -p "Возьми тикет ${TICKET} в работу по пайплайну Feature. Учитывай BACKEND_AVAILABLE из .env."
