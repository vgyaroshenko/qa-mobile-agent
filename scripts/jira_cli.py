#!/usr/bin/env python3
"""Minimal Jira CLI for the WildSmile QA agent.

Reads credentials from .env in the repo root (JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN).

Commands:
  fetch   <ISSUE_KEY>                       — print ticket details to stdout
  new-bug --title "..." --lang RU --project G0W  — create Bug (body from stdin)
  attach  <ISSUE_KEY> <FILE_PATH>           — attach file to issue
  comment <ISSUE_KEY>                       — add comment (text from stdin)
"""

import os
import re
import sys
import argparse
import requests
from pathlib import Path
from requests.auth import HTTPBasicAuth

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass  # Fall back to environment variables already set

JIRA_URL   = os.getenv("JIRA_BASE_URL", "").rstrip("/")
JIRA_EMAIL = os.getenv("JIRA_EMAIL", "")
JIRA_TOKEN = os.getenv("JIRA_API_TOKEN", "")

_LANG_MAP = {"RU": "Russian", "UA": "Ukrainian", "EN": "English"}

_LABELS = {
    "Russian": {
        "ENV":        "Окружение",
        "DESC":       "Описание проблемы",
        "STEPS":      "Шаги воспроизведения",
        "EXPECTED":   "Ожидаемый результат",
        "ACTUAL":     "Фактический результат",
        "ADDITIONAL": "Дополнительная информация",
    },
    "Ukrainian": {
        "ENV":        "Оточення",
        "DESC":       "Опис проблеми",
        "STEPS":      "Кроки для відтворення",
        "EXPECTED":   "Очікуваний результат",
        "ACTUAL":     "Фактичний результат",
        "ADDITIONAL": "Додаткова інформація",
    },
    "English": {
        "ENV":        "Environment",
        "DESC":       "Problem Description",
        "STEPS":      "Steps to Reproduce",
        "EXPECTED":   "Expected Result",
        "ACTUAL":     "Actual Result",
        "ADDITIONAL": "Additional Information",
    },
}

_SKIP = {"не указано", "не вказано", "not specified", "нет", "немає", "none", "n/a"}


# ── helpers ──────────────────────────────────────────────────────────────────

def _auth():
    return HTTPBasicAuth(JIRA_EMAIL, JIRA_TOKEN)

def _headers():
    return {"Accept": "application/json", "Content-Type": "application/json"}

def _extract_text(node) -> str:
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "\n".join(filter(None, (_extract_text(i) for i in node)))
    if not isinstance(node, dict):
        return ""
    t = node.get("type")
    children = node.get("content", [])
    if t == "text":
        return node.get("text", "")
    if t == "orderedList":
        return "\n".join(
            f"{i+1}. {_extract_text(c).strip()}" for i, c in enumerate(children)
        )
    if t == "bulletList":
        return "\n".join(f"- {_extract_text(c).strip()}" for c in children)
    if t in ("listItem", "paragraph"):
        return " ".join(filter(None, (_extract_text(c) for c in children)))
    return "\n".join(filter(None, (_extract_text(c) for c in children)))


def _structured_to_adf(body: str, language: str = "Russian") -> dict:
    """Convert ##SECTION## markers to Atlassian Document Format."""
    labels = _LABELS.get(language, _LABELS["Russian"])

    sections = {}
    for m in re.finditer(r"##(\w+)##\n(.*?)(?=##\w+##|\Z)", body, re.DOTALL):
        sections[m.group(1)] = m.group(2).strip()

    if not sections:
        return {"type": "doc", "version": 1, "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": body.strip()}]}
        ]}

    content = []
    for key in ("ENV", "DESC", "STEPS", "EXPECTED", "ACTUAL", "ADDITIONAL"):
        text = sections.get(key, "")
        if not text or text.lower() in _SKIP:
            continue

        content.append({
            "type": "heading", "attrs": {"level": 3},
            "content": [{"type": "text", "text": labels[key]}],
        })

        if key == "STEPS":
            items = [
                {"type": "listItem", "content": [{"type": "paragraph", "content": [
                    {"type": "text", "text": re.sub(r"^\d+\.\s*", "", line.strip())}
                ]}]}
                for line in text.splitlines() if line.strip()
            ]
            if items:
                content.append({"type": "orderedList", "content": items})
        elif key in ("EXPECTED", "ACTUAL"):
            items = [
                {"type": "listItem", "content": [{"type": "paragraph", "content": [
                    {"type": "text", "text": line.lstrip("-• ").strip()}
                ]}]}
                for line in text.splitlines() if line.strip()
            ]
            if items:
                content.append({"type": "bulletList", "content": items})
        else:
            content.append({"type": "paragraph", "content": [{"type": "text", "text": text}]})

    return {"type": "doc", "version": 1, "content": content}


# ── commands ─────────────────────────────────────────────────────────────────

def cmd_fetch(args):
    r = requests.get(
        f"{JIRA_URL}/rest/api/3/issue/{args.issue_key}",
        auth=_auth(), headers=_headers(),
    )
    r.raise_for_status()
    fields = r.json()["fields"]

    reporter = fields.get("reporter") or {}
    print(f"KEY: {args.issue_key}")
    print(f"TYPE: {fields['issuetype']['name']}")
    print(f"STATUS: {fields['status']['name']}")
    print(f"TITLE: {fields.get('summary', '')}")
    print(f"REPORTER: {reporter.get('displayName', '')}")
    print(f"REPORTER_ID: {reporter.get('accountId', '')}")
    print(f"\nDESCRIPTION:\n{_extract_text(fields.get('description')) or 'Отсутствует'}")
    print(f"\nACCEPTANCE_CRITERIA:\n{_extract_text(fields.get('customfield_10016')) or 'Не указано'}")

    cr = requests.get(
        f"{JIRA_URL}/rest/api/3/issue/{args.issue_key}/comment",
        auth=_auth(), headers=_headers(),
        params={"maxResults": 50, "orderBy": "created"},
    )
    if cr.ok:
        comments = cr.json().get("comments", [])
        if comments:
            print(f"\nCOMMENTS ({len(comments)}):")
            for i, c in enumerate(comments, 1):
                author = (c.get("author") or {}).get("displayName", "Unknown")
                date   = (c.get("created") or "")[:10]
                print(f"\n[{i}] {author} ({date}):")
                print(_extract_text(c.get("body")))
        else:
            print("\nCOMMENTS: Нет")


def cmd_new_bug(args):
    body = sys.stdin.read().strip()
    if not body:
        print("Ошибка: тело описания пустое", file=sys.stderr)
        sys.exit(1)

    language = _LANG_MAP.get(args.lang.upper(), "Russian")
    fields = {
        "project":     {"key": args.project},
        "summary":     args.title[:80],
        "description": _structured_to_adf(body, language),
        "issuetype":   {"name": "Bug"},
    }

    r = requests.post(
        f"{JIRA_URL}/rest/api/3/issue",
        json={"fields": fields}, auth=_auth(), headers=_headers(),
    )
    r.raise_for_status()
    key = r.json()["key"]
    print(f"Баг создан: {key}")
    print(f"Ссылка: {JIRA_URL}/browse/{key}")


def cmd_attach(args):
    headers = {"X-Atlassian-Token": "no-check", "Accept": "application/json"}
    with open(args.file_path, "rb") as f:
        r = requests.post(
            f"{JIRA_URL}/rest/api/3/issue/{args.issue_key}/attachments",
            auth=_auth(), headers=headers,
            files={"file": (os.path.basename(args.file_path), f)},
        )
    r.raise_for_status()
    print(f"Файл прикреплён: {os.path.basename(args.file_path)}")
    print(f"Ссылка: {JIRA_URL}/browse/{args.issue_key}")


def cmd_comment(args):
    text = sys.stdin.read().strip()
    if not text:
        print("Ошибка: текст комментария пустой", file=sys.stderr)
        sys.exit(1)

    payload = {"body": {"type": "doc", "version": 1, "content": [
        {"type": "paragraph", "content": [{"type": "text", "text": text}]}
    ]}}
    r = requests.post(
        f"{JIRA_URL}/rest/api/3/issue/{args.issue_key}/comment",
        json=payload, auth=_auth(), headers=_headers(),
    )
    r.raise_for_status()
    print(f"Комментарий добавлен к {args.issue_key}")


# ── entry point ───────────────────────────────────────────────────────────────

def main():
    if not all([JIRA_URL, JIRA_EMAIL, JIRA_TOKEN]):
        print(
            "Ошибка: JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN должны быть заданы в .env",
            file=sys.stderr,
        )
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Jira CLI — WildSmile QA agent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("fetch", help="Получить данные тикета")
    p.add_argument("issue_key")

    p = sub.add_parser("new-bug", help="Создать баг (тело из stdin)")
    p.add_argument("--title",   required=True, help="Заголовок, до 80 символов")
    p.add_argument("--lang",    default="RU",  help="RU | UA | EN")
    p.add_argument("--project", required=True, help="Ключ проекта, напр. G0W")

    p = sub.add_parser("attach", help="Прикрепить файл к тикету")
    p.add_argument("issue_key")
    p.add_argument("file_path")

    p = sub.add_parser("comment", help="Добавить комментарий (текст из stdin)")
    p.add_argument("issue_key")

    args = parser.parse_args()
    {"fetch": cmd_fetch, "new-bug": cmd_new_bug,
     "attach": cmd_attach, "comment": cmd_comment}[args.cmd](args)


if __name__ == "__main__":
    main()
