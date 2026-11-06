"""Convert official ChatGPT conversations.json/export ZIP into conservative LOCAL_ONLY task candidates.

This is NOT ChatGPT live sync, user must obtain official ChatGPT data export.
Dry-run by default; --write creates source-referenced review-first JSONL.
Never elevates source status to done or sends conversation contents to cloud.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import zipfile

MAX_BYTES = 200 * 1024 * 1024
ACTION = re.compile(
    r"(?im)^\s*(?:[#>*\-\d. ]{0,12})?(?:bitte|erstell(?:e|en)|implementier(?:e|en)|setze|pr[üu]f(?:e|en)|"
    r"fix(?:e|en)?|installier(?:e|en)|nutze|f[üu]hre|verbinde|teste|analysier(?:e|en)|"
    r"sammle|suche|exportier(?:e|en)|aktualisier(?:e|en)|[üu]berwach(?:e|en)|"
    r"automatisier(?:e|en)|starte|bau(?:e|en)|create|build|implement|set up|check|review|"
    r"deploy|install|integrate|sync|connect|#fix:)\b"
)
CREDENTIALS = [
    re.compile(r"(?i)(?:sk-|ghp_|xox[baprs]-)[a-z0-9_-]{12,}"),
    re.compile(r"(?i)(?:password|passwd|api[_ -]?key|secret|token)\s*[:=]\s*[^\s;]+"),
]

def load(path: Path):
    if not path.is_file():
        raise SystemExit("Official data export file missing")
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            matches = [x for x in z.infolist() if x.filename == "conversations.json"]
            if len(matches) != 1 or matches[0].file_size > MAX_BYTES:
                raise SystemExit("No single valid conversations.json inside official ZIP")
            with z.open(matches[0]) as handle:
                data = handle.read(MAX_BYTES + 1)
    else:
        if path.name != "conversations.json" or path.stat().st_size > MAX_BYTES:
            raise SystemExit("Expected official conversations.json (max 200 MB)")
        data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise SystemExit("Export exceeds size limit")
    obj = json.loads(data)
    if not isinstance(obj, list):
        raise SystemExit("Expected conversations array")
    return obj

def redact(text: str):
    for pattern in CREDENTIALS:
        text = pattern.sub("[REDACTED_SECRET]", text)
    return text

def candidates(conversations):
    seen = set()
    records = []
    scanned = 0
    for conv in conversations:
        if not isinstance(conv, dict):
            continue
        cid = str(conv.get("id") or conv.get("conversation_id") or "")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{8,100}", cid):
            continue
        nodes = conv.get("mapping") or {}
        if not isinstance(nodes, dict):
            continue
        for node in nodes.values():
            if not isinstance(node, dict):
                continue
            msg = node.get("message")
            if not isinstance(msg, dict) or (msg.get("author") or {}).get("role") != "user":
                continue
            mid = str(msg.get("id") or "")
            if not re.fullmatch(r"[a-zA-Z0-9_-]{8,100}", mid):
                continue
            parts = (msg.get("content") or {}).get("parts") or []
            text = "\n".join(p for p in parts if isinstance(p, str)).strip()
            scanned += 1
            if not text or not ACTION.search(text[:1600]):
                continue
            ref = cid + ":" + mid
            if ref in seen:
                continue
            seen.add(ref)
            clean = redact(text[:3000])
            title = next((line.strip(" #>*-") for line in clean.splitlines() if line.strip()), "")
            if not title:
                continue
            records.append({
                "source_system": "chatgpt_export",
                "source_ref": ref,
                "title": title[:290],
                "project": "ChatGPT-Inbox / Untriaged",
                "description": "Aus offizieller ChatGPT-Datenkopie, Benutzerauftrag ohne Abschlussnachweis: " + clean[:1800],
                "acceptance_criteria": "Quelle und Auftragskontext prüfen; Akzeptanzkriterien festlegen; Evidenz unabhängig bestätigen. Kein Status aus Chattext übernehmen.",
                "sensitivity": "LOCAL_ONLY",
                "priority": 2
            })
    return scanned, records

def selftest():
    src = [{"id":"conv-123456789","mapping":{"n1":{"message":{
        "id":"msg-123456789","author":{"role":"user"},
        "content":{"parts":["Bitte installiere den Task-Hub."]}}}}}]
    scanned, out = candidates(src)
    assert scanned == 1 and len(out) == 1
    assert out[0]["sensitivity"] == "LOCAL_ONLY" and out[0]["source_ref"] == "conv-123456789:msg-123456789"
    print('CHATGPT_CAPTURE_SELFTEST=PASS')

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--write", action="store_true")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args()
    if args.selftest:
        selftest()
        return
    if not args.source:
        raise SystemExit("Provide --source official ChatGPT export ZIP or conversations.json")
    scanned, records = candidates(load(args.source))
    if args.write:
        if not args.out:
            raise SystemExit("Provide explicit private --out path")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if args.out.exists():
            raise SystemExit("Refusing to overwrite existing chat export capture")
        with args.out.open("x", encoding="utf-8") as dst:
            for obj in records:
                dst.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(json.dumps({"source": "official ChatGPT export", "user_messages_scanned": scanned,
                      "task_candidates": len(records), "written": args.write,
                      "private_only": True, "all_unverified": True,
                      "automatic_live_chat_capture": False}, ensure_ascii=True))

if __name__ == "__main__":
    main()
