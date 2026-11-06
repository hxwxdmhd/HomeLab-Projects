"""Deterministic, conservative execution route recommendations.

No model calls, secrets or execution. Operators approve delegation via task_delegate.
"""
from .auth import Principal, cloud_route
from .store import TaskStore

CODE = ("python", "skript", "script", "code", "repository", "pull request", "refactor", "test", "ci", "api")
HLS = ("docker", "container", "wsl", "server", "netzwerk", "firewall", "backup", "nextcloud", "host")
RESEARCH = ("recherche", "research", "preis", "markt", "lead", "quelle", "trend", "analyse", "vergleich")
FOUNDRY = ("foundry", "azure", "orchestrierung", "agent service", "modell", "deployment cloud")


def suggest_route(task: dict) -> dict:
    text = (task["title"] + " " + task["description"]).casefold()
    sensitivity = task["sensitivity"]
    if any(k in text for k in CODE):
        route, reason = "codex", "Code-/Testhinweis; lokale Codeausführung bevorzugt"
    elif any(k in text for k in HLS):
        route, reason = "hls", "Infrastrukturaufgabe; bleibt auf der HO-Workstation"
    elif sensitivity == "CLOUD_SAFE" and any(k in text for k in FOUNDRY):
        route, reason = "foundry", "Explizit Cloud-freigegebene Cloud-Orchestrierung"
    elif sensitivity == "CLOUD_SAFE" and any(k in text for k in RESEARCH):
        route, reason = "perplexity", "Explizit Cloud-freigegebene Recherche"
    else:
        route, reason = "local", "Konservativer Standard: lokale Bearbeitung"
    if sensitivity != "CLOUD_SAFE" and cloud_route(route):
        route, reason = "local", "Sensitive Aufgabe darf keinen Cloud-Executor erhalten"
    return {"task_id": task["id"], "route": route,
            "owner": "cloud_worker" if cloud_route(route) else "worker",
            "reason": reason, "sensitivity": sensitivity, "requires_operator_approval": True,
            "actually_dispatched": False}
