#!/usr/bin/env bash
# PostToolUse hook (Write|Edit|MultiEdit): when a bug-reports/**/*.md file's
# "Статус" field contains "Closed", move it into bug-reports/archive/
# (created on first use). Safe no-op for any other file.
set -euo pipefail

input="$(cat)"
file_path="$(printf '%s' "$input" | jq -r '.tool_input.file_path // .tool_response.filePath // empty' 2>/dev/null || true)"

[ -z "$file_path" ] && exit 0
[ -f "$file_path" ] || exit 0

case "$file_path" in
  bug-reports/archive/*|*/bug-reports/archive/*) exit 0 ;;
  bug-reports/*.md|*/bug-reports/*.md) ;;
  *) exit 0 ;;
esac

if grep -qE '\*\*Статус:\*\*.*Closed' "$file_path"; then
  bug_reports_dir="$(printf '%s' "$file_path" | sed -E 's#(.*bug-reports)/.*#\1#')"
  archive_dir="$bug_reports_dir/archive"
  mkdir -p "$archive_dir"
  base_name="$(basename "$file_path")"
  target_path="$archive_dir/$base_name"

  if [ "$file_path" != "$target_path" ]; then
    mv "$file_path" "$target_path"
    printf '{"systemMessage": "Archived %s to bug-reports/archive/ (status: Closed)"}\n' "$base_name"
  fi
fi
