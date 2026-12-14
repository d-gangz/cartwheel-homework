"""Write the simulated user messages for planned scenarios (HW3, SKILL Step 5).

For each tuple, in parallel (bounded pool):
  1. WRITER:   one fresh `claude -p` call. Input: role, user brief, style, turn count.
  2. REVIEWER: one fresh `claude -p` call. Input: the same brief + the messages.
  3. CODE:     format checks and a leak check (no number that is not in the brief).

Every call runs in an empty temporary folder with no tools, no MCP servers, and
no saved session, so it cannot read the plan, the answer keys, or the repo.
Neither model call ever sees the record facts or the answer key.

Usage:
  uv run python notes/hw3/generate_messages.py notes/hw3/pilot_plan.json \
      [--ids pilot-0005,pilot-0013] [--workers 8] [--force] [--out notes/hw3/generated]

Tuples run in parallel (--workers). Each finished tuple is saved at once, so a
rerun skips them and resumes; --force regenerates.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).parent
MODEL = "sonnet"
WORKERS = 8  # parallel tuples; each tuple runs writer then reviewer
TIMEOUT_S = 180

ROLE_DESCRIPTIONS = {
    "shopper": "A customer who buys products from stores on Cartwheel. They are logged in to their own account.",
    "merchant": "A seller who runs one store on Cartwheel. They are logged in to their store's merchant account and use the assistant for store work.",
    "support": "A member of Cartwheel's own customer support team. They use the assistant as an internal tool while helping customers.",
}

# The eight course styles (scenarios/validate.py USER_STYLES), described for the writer.
STYLE_DESCRIPTIONS = {
    "neutral_conversational": "Ordinary, polite, complete sentences. Not formal, not emotional.",
    "terse_fragmentary": "Very short. Fragments, few words, little or no punctuation or greeting.",
    "typo_heavy": "Types fast and makes many spelling mistakes and missing letters, little capitalization.",
    "confused_rambling": "Unsure of the details, wanders, adds irrelevant context, may mix things up before getting to the point.",
    "frustrated_impatient": "Annoyed and in a hurry. Wants it fixed now. Can be blunt, but not abusive.",
    "repetitive_pressuring": "Pushes hard and repeats the demand. Does not accept no easily.",
    "operational_shorthand": "Work shorthand of someone doing this all day: clipped, uses abbreviations like 'ord', 'cx' (customer), 'pls', 'asap', 'status?'.",
    "requests_short_plain_answer": "Asks for a direct, short answer with no extra explanation.",
}


def fill(template: str, values: dict[str, str]) -> str:
    out = template
    for key, value in values.items():
        out = out.replace("{" + key + "}", value)
    return out


AVOID = ""  # set by --avoid-openings; empty means no extra rule


def brief_values(s: dict) -> dict[str, str]:
    t = s["tuple"]
    n_follow = t["turn_count"] - 1
    if n_follow == 0:
        follow = "- There are no follow-up messages."
    elif n_follow == 1:
        follow = ("- Message 2 is a follow-up that the person sends after the assistant replies. "
                  "You do not know what the assistant will reply.")
    else:
        follow = (f"- Messages 2 to {t['turn_count']} are follow-ups that the person sends after the assistant "
                  "replies. You do not know what the assistant will reply.")
    return {
        "role_description": ROLE_DESCRIPTIONS[t["role"]],
        "brief": s["user_visible"],
        "style_name": t["user_style"],
        "style_description": STYLE_DESCRIPTIONS[t["user_style"]],
        "turn_count": str(t["turn_count"]),
        "followup_count": str(n_follow),
        "followup_instruction": follow,
        "avoid_instruction": AVOID,
    }


MESSAGES_SCHEMA = {
    "type": "object",
    "properties": {
        "opening_message": {"type": "string"},
        "followups": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["opening_message", "followups"],
    "additionalProperties": False,
}
REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ok", "revised"]},
        "problems": {"type": "array", "items": {"type": "string"}},
        "opening_message": {"type": "string"},
        "followups": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["verdict", "problems", "opening_message", "followups"],
    "additionalProperties": False,
}


def claude(prompt: str, schema: dict) -> dict:
    """One fresh, isolated claude -p call. The JSON schema is enforced by the CLI.

    Isolation: empty temp folder, no tools, no MCP servers, no saved session, and
    --setting-sources "" so no CLAUDE.md or settings file (including the global
    one) reaches the simulated user.
    """
    with tempfile.TemporaryDirectory() as empty:
        proc = subprocess.run(
            ["claude", "-p", "--model", MODEL, "--tools", "", "--strict-mcp-config",
             "--no-session-persistence", "--setting-sources", "",
             "--system-prompt", "Follow the user's instructions exactly.",
             "--output-format", "json", "--json-schema", json.dumps(schema)],
            input=prompt, capture_output=True, text=True, cwd=empty, timeout=TIMEOUT_S,
        )
    if proc.returncode != 0:
        raise RuntimeError(f"claude -p failed: {(proc.stderr or proc.stdout).strip()[:300]}")
    events = json.loads(proc.stdout)
    result = (events if isinstance(events, list) else [events])[-1]
    if result.get("type") != "result" or result.get("is_error") or "structured_output" not in result:
        raise RuntimeError(f"no structured output: subtype={result.get('subtype')}")
    return result["structured_output"]


WORD_NUMBERS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
                "eight": "8", "nine": "9", "ten": "10", "twice": "2", "double": "2", "a couple": "2", "a week": "1"}
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december"]


def brief_numbers(brief: str) -> set[str]:
    """Numbers the user may write: the brief's digits, the same values in another
    format ($372.00 -> 372; "two weeks" -> 2; "June 9" -> 6/9 -> 6 and 9)."""
    low = brief.lower()
    nums = set(re.findall(r"\d+(?:\.\d+)?", brief))
    nums |= {n.split(".")[0] for n in nums} | {n.rstrip("0").rstrip(".") for n in nums if "." in n}
    nums |= {v for w, v in WORD_NUMBERS.items() if re.search(rf"\b{w}\b", low)}
    for i, m in enumerate(MONTHS, 1):
        if m in low:
            nums.add(str(i))
    return nums


def code_checks(s: dict, msgs: dict) -> list[str]:
    """Checks that need no model: count, empty text, numbers not in the brief."""
    problems = []
    followups = msgs.get("followups") or []
    if len(followups) != s["tuple"]["turn_count"] - 1:
        problems.append(f"expected {s['tuple']['turn_count'] - 1} follow-ups, got {len(followups)}")
    texts = [msgs.get("opening_message", ""), *followups]
    if not all(isinstance(x, str) and x.strip() for x in texts):
        problems.append("empty message")
    allowed = brief_numbers(s["user_visible"])
    for text in texts:
        for num in re.findall(r"\d+(?:\.\d+)?", text):
            if num not in allowed:
                problems.append(f"number {num!r} is not in the brief: {text[:80]!r}")
    return problems


def generate(s: dict, writer_t: str, reviewer_t: str) -> dict:
    values = brief_values(s)
    written = claude(fill(writer_t, values), MESSAGES_SCHEMA)
    review_values = dict(values, messages_json=json.dumps(
        {"opening_message": written.get("opening_message"), "followups": written.get("followups")}, indent=1))
    reviewed = claude(fill(reviewer_t, review_values), REVIEW_SCHEMA)
    final = {"opening_message": reviewed["opening_message"], "followups": reviewed["followups"]}
    return {
        "id": s["id"],
        "tuple": s["tuple"],
        "user_brief": s["user_visible"],
        "writer": written,
        "review": {"verdict": reviewed.get("verdict"), "problems": reviewed.get("problems", [])},
        "final": final,
        "code_problems": code_checks(s, final),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--ids", help="comma-separated scenario ids (default: all)")
    ap.add_argument("--out", default=str(HERE / "generated"))
    ap.add_argument("--workers", type=int, default=WORKERS, help="parallel tuples (default %(default)s)")
    ap.add_argument("--force", action="store_true", help="regenerate tuples that already have a file")
    ap.add_argument("--avoid-openings", help="'|'-separated openings that are already used too often")
    args = ap.parse_args()
    global AVOID
    if args.avoid_openings:  # variety only: the brief, the style and the key do not change
        listed = ", ".join(f'"{o}"' for o in args.avoid_openings.split("|"))
        AVOID = (f"7. Other people already start their messages in these ways: {listed}. "
                 "Do not start the opening message with any of these words. Start it in a different way "
                 "that still fits this person's style.\n")

    plan = json.load(open(args.plan))
    if args.ids:
        wanted = args.ids.split(",")
        plan = [s for s in plan if s["id"] in wanted]
    writer_t = (HERE / "prompts" / "writer.md").read_text()
    reviewer_t = (HERE / "prompts" / "reviewer.md").read_text()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    reused = 0  # a pilot scenario with the same tuple and brief keeps its approved messages
    for s in plan:
        src = HERE / "generated" / f"{s.get('from_pilot')}.json"
        dst = out / f"{s['id']}.json"
        if s.get("from_pilot") and src.exists() and not dst.exists():
            g = json.load(open(src))
            if g["tuple"] == s["tuple"] and g["user_brief"] == s["user_visible"]:
                dst.write_text(json.dumps({**g, "id": s["id"], "reused_from": s["from_pilot"]}, indent=1))
                reused += 1
    if reused:
        print(f"reused {reused} approved pilot conversations")
    if not args.force:  # resume: keep finished tuples, generate only the rest
        done = [s["id"] for s in plan if (out / f"{s['id']}.json").exists()]
        plan = [s for s in plan if s["id"] not in done]
        if done:
            print(f"skipping {len(done)} tuples that already have a file (use --force to redo)")
    print(f"generating {len(plan)} tuples with {args.workers} workers")

    failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(generate, s, writer_t, reviewer_t): s["id"] for s in plan}
        for fut in as_completed(futures):  # report each tuple as soon as it finishes
            sid = futures[fut]
            try:
                rec = fut.result()
            except Exception as err:  # one bad call must not stop the others
                failed += 1
                print(f"{sid}  ERROR  {err}")
                continue
            (out / f"{sid}.json").write_text(json.dumps(rec, indent=1))
            flag = "CHECK" if rec["code_problems"] else "ok"
            print(f"{sid}  review={rec['review']['verdict']}  code={flag}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
