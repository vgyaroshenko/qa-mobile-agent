#!/usr/bin/env bash
# Удаляет файлы доказательств (скриншоты, дампы иерархии, логи) старше N дней.
# Использование: ./scripts/cleanup-evidence.sh [дней]
# По умолчанию: 7 дней
#
# Папки .gitkeep не трогает. Структура папок сохраняется в git.
set -euo pipefail

DAYS="${1:-7}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EVIDENCE="$ROOT/evidence"

echo "Очистка evidence/ — удаляю файлы старше ${DAYS} дней..."

deleted=0
while IFS= read -r -d '' file; do
    rm "$file"
    echo "  удалён: ${file#"$ROOT/"}"
    deleted=$((deleted + 1))
done < <(find "$EVIDENCE" -type f ! -name '.gitkeep' -mtime +"$DAYS" -print0)

echo "Готово. Удалено файлов: $deleted"
