"""Claude Code hook: every reply in an accounting workspace opens with the progress line.

Only during a full BAS or tax run (manage-accounting): a single skill ("classify my transactions")
gets no BAS progress line and is never sent back for one.

`prompt` (UserPromptSubmit) puts the current line in front of the agent before it answers.
`stop` (Stop) checks the reply; when it does not open with the line, it sends the agent back
once to write a short closing message that does. Outside a workspace, both do nothing.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.install import check_environment

# Packages installed privately by the setup check (openpyxl for the live workbook).
check_environment.activate()

MARK = "📍"


def find_db(cwd):
    for folder in [Path(cwd), *Path(cwd).parents]:
        db = folder / "db" / "accounting.db"
        if db.is_file():
            return db
    return None


def progress_line(db):
    from scripts.agent import next_step

    return next_step.guidance(db).get("progress")


def turn_texts(transcript):
    """The assistant's text blocks since the user's last message, in order."""
    texts = []
    for raw in Path(transcript).read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        content = (entry.get("message") or {}).get("content")
        if entry.get("type") == "user":
            typed = isinstance(content, str) or any(
                isinstance(b, dict) and b.get("type") == "text" for b in content or [])
            if typed:
                texts = []
        elif entry.get("type") == "assistant" and isinstance(content, list):
            texts += [b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text"]
    return [t for t in texts if t.strip()]


def opens_with_line(texts):
    return bool(texts) and any(t.lstrip().startswith(MARK) for t in (texts[0], texts[-1]))


FULL_RUN = re.compile(r"\bmanage\b|\b(continue|resume|start|prepare|do)\b[^.?!]{0,20}\b(bas|tax return)\b", re.I)


def full_run(event):
    """True once this chat runs the whole BAS or tax return: the user asked for it, or the
    manage-accounting skill was loaded in this chat."""
    if FULL_RUN.search(str(event.get("prompt") or "")):
        return True
    path = event.get("transcript_path")
    try:
        return bool(path) and "skills/manage-accounting" in Path(path).read_text(encoding="utf-8")
    except OSError:
        return False


def on_prompt(event, db):
    if not full_run(event):
        return
    line = progress_line(db)
    if line:
        print(f"Start your reply with this line, word for word, on its own line: {line}\n"
              "If you change the books this turn, use the `say_first` line of the last command "
              "instead. Write in plain English: no account codes, Dr/Cr or bookkeeping jargon.")


def on_stop(event, db):
    if event.get("stop_hook_active") or not full_run(event):
        return  # Sent back once already (never loop), or a single skill: no BAS line.
    last = event.get("last_assistant_message")
    texts = [last] if isinstance(last, str) and last.strip() else []
    if event.get("transcript_path") and Path(event["transcript_path"]).is_file():
        texts = turn_texts(event["transcript_path"]) or texts
    if not texts or opens_with_line(texts):
        return
    line = progress_line(db)
    if line:
        print(json.dumps({"decision": "block", "reason": (
            f"Your reply did not open with the progress line. Write one short message that starts "
            f"with this line, word for word, on its own line: {line}\n"
            "Then, in one or two plain sentences, say what needs the user next. Do no other work.")}))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        event = json.load(sys.stdin)
        db = find_db(event.get("cwd") or ".")
        if db is None:
            return
        {"prompt": on_prompt, "stop": on_stop}.get(mode, lambda e, d: None)(event, db)
    except Exception:  # A hook must never break the chat.
        return


if __name__ == "__main__":
    main()
