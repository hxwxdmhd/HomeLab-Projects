# HKM Task Hub — HO-Workstation Deployment-Nachweis

Datum: 2026-11-06. Ziel: Windows 11 Pro / Docker Desktop. Git-Branch: `hkm/task-hub-mcp-20261106`.

## Installierter Stand
- Pfad: `C:\Users\wsAdmin\HLS-BusinessWorkspace\BUSINESS\03-Projekte\HKM-Task-Hub\services\hkm-task-hub`
- Compose-Projekt: `hkm-task-hub`; Services: `postgres`, `mcp`, `board`.
- PostgreSQL 16 mit eigenem Docker-Volume; nicht mit dem vorhandenen, fehlerhaft neu startenden `homelab-postgres-1` gekoppelt.
- Eigenes Netzwerk `10.254.242.0/28`, weil Dockers Standard-IP-Pools erschöpft sind. Bei späteren Änderungen das gesamte Docker-/VPN-Routing erneut prüfen.
- MCP: `http://127.0.0.1:8643/mcp`; Board: `http://127.0.0.1:8645`. Keine WAN-Freigabe.
- Die 7 geheimen Tokens wurden lokal erzeugt und stehen ausschließlich in `.env`, mit restriktiver Windows-ACL. `.env` ist Git-ignoriert und durch `.dockerignore` vom Docker-Build-Kontext ausgeschlossen.

## Ausgeführte Prüfungen
1. Docker-Compose-Konfiguration und Python-Compile: PASS.
2. PostgreSQL-Healthcheck: HEALTHY. MCP-Healthcheck: HEALTHY.
3. Unauthentifizierter MCP-Request: HTTP 401.
4. MCP SDK 2.3.0: authentifizierte Initialisierung, 14 Tools, `task_health`, `task_list` für Operator, Worker, Cloud-Reader: PASS.
5. Datenschutz-Gate: Cloud-Reader sieht keine `LOCAL_ONLY`-Startaufgaben. Worker darf `task_verify` nicht ausführen.
6. Board: `/healthz` HTTP 200; `/api/tasks` ohne Token 401, mit lokalem Operator-Token 200.
7. Zehn Startaufgaben importiert (Quellen `HKM-plan`); keine alten Chat-/Nextcloud-Aufgaben oder privaten Unterlagen importiert.
8. MCP E2E: `task_capture -> task_delegate -> task_claim -> task_submit -> task_verify`, abschließender Zustand `done`, 5 Audit-Ereignisse. Ein zusätzlicher eindeutig als Integrationstest gekennzeichneter Task.
9. Lokaler PostgreSQL-Custom-Backup erstellt und in temporäre Testdatenbank zurückgespielt: 2 Tabellen erfolgreich, temporäre Datenbank danach gelöscht. Snapshot 9790 Byte. Es handelt sich um eine manuelle, nicht verschlüsselte Momentaufnahme mit restriktiver NTFS-ACL.

## Codex-Anbindung
Globaler Codex MCP-Server `hkm-task-hub` als `streamable_http` auf Loopback registriert; `bearer_token_env_var=HKM_CLOUD_WORKER_TOKEN`. Codex sieht damit nur explizit `CLOUD_SAFE`-klassifizierte Aufgaben. Kein Operator-/Admin-Token an Codex.
- Nach `cd services/hkm-task-hub`: `& .\scripts\Start-HKM-Codex.ps1` lädt das Token nur für die Dauer der gestarteten Codex-Sitzung.
- `& .\scripts\Start-HKM-Codex.ps1 -CheckOnly` prüft die Konfiguration, ohne Codex auszuführen.
- Normal gestartete Codex-Prozesse erhalten das Token nicht automatisch. Aktuell ist noch kein eigenständig arbeitender Codex-Executor oder Dispatcher angeschlossen.

## Operativer Zustand und Grenzen
- Laufende Container: `hkm-task-hub-postgres-1`, `hkm-task-hub-mcp-1`, `hkm-task-hub-board-1` (restart `unless-stopped`).
- Keine externe ChatGPT-/Grok-/Perplexity-/Foundry-Anbindung oder öffentlicher MCP-Endpoint. OAuth2.1/TLS fehlen weiterhin.
- Keine automatische Übernahme aller alten Chat-/Sheets-/Nextcloud-Aufgaben; kein automatisierter Judge und kein zeitgesteuertes verschlüsseltes Backup.
- Ein `task_verify`-API-Aufruf benötigt einen separaten Verifier-Berechtigten. Die API validiert Rollen und Evidenzreferenzen, führt aber noch **keine** unabhängigen Tests selbst aus.
- Vor produktionskritischem Mehrbenutzerbetrieb: unabhängiges Prüfprogramm, PKI/OAuth, PostgreSQL-RLS, Migrationsstrategie, Verschlüsselung und Backup-Rotation ergänzen.

## Betrieb
```powershell
cd C:\Users\wsAdmin\HLS-BusinessWorkspace\BUSINESS\03-Projekte\HKM-Task-Hub\services\hkm-task-hub
docker compose --profile board ps
docker compose logs --tail=50 mcp
& .\scripts\Start-HKM-Codex.ps1 -CheckOnly
```
