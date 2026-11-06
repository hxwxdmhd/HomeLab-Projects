# HKM Task Hub — Integrations-, Ausführungs- und Sicherheitsreview (06.11.2026)

## Tatsächlich live geprüfte Host-Komponenten
- HO-Workstation erreichbar über Remote Desktop Commander; Compose `postgres` und `mcp` healthy, `board` erreichbar.
- Lokale Test-Suite: **16/16 passed** (vor nächster Änderung erneut ausführen).
- Echte PostgreSQL-Aufgaben: 425–426 Einträge während der Prüfung, inklusive 56 archivierten Quellaliasen (nicht gelöscht).
- HKM-Agentenfirma: 56 SQLite-Quellen; CSV-Snapshot 53 IDs; 3 zusätzliche SQLite-IDs. Alle neu erfassten Quellen verbleiben unabhängig von Legacy-Status in `inbox/unread` und `LOCAL_ONLY`.
- Quellreconciliation: 56 archivierte Dubletten-Aliase der 359 `hkm_reconciled`-Einträge, 303 in der Inbox. Vor erneuter automatischer Bereinigung Quelle, Schlüssel und historische Auditdaten prüfen.
- Dispatcher: begrenzter lokaler Testlauf `OPS-02` erfolgreich; nur Entwurf `QA_REVIEWED` eingereicht; Hub-Status `review`, keine automatische Freigabe.
- Verifier: unabhängige Dateiprüfung meldet `AUD-01`, `OPS-01`, `OPS-02` als `HUMAN_REVIEW_REQUIRED`; nur bei objektivem Fehler ist ein getrenntes `changes_needed` vorgesehen.
- Windows-Aufgaben: `HKM-TaskHub-Capture` alle 30 Minuten, `HKM-TaskHub-Local-Dispatch` stündlich, `HKM-TaskHub-EncryptedBackup` täglich 03:30. Stände im Task Scheduler prüfen; kein unüberwachter Geschäftsfreigabeprozess.
- AES-256-GCM Snapshot aus PostgreSQL erfolgreich verschlüsselt, authentisiert, entschlüsselt und in unabhängige Testdatenbank zurückgespielt. Restore: **426 Zeilen**. Backup-Key ist lokal separat; Offline-Key-Recovery erforderlich.
- Codex CLI mit `hkm-task-hub` als Streamable HTTP MCP registriert; Cloud-Worker-Token wird nur durch `scripts/Start-HKM-Codex.ps1` in einen Prozess geladen.

## Tailscale Serve — ausschließlich Tailnet
- Internes HTTPS: `https://ho-workstation.tailcf82e4.ts.net:8446/mcp`
- `tailscale serve --https=8446` ist **tailnet only**, kein Funnel auf diesem Port.
- Reverse-Proxy-Ziel: `http://127.0.0.1:8643`; der Host-Port bleibt Loopback.
- `.env` auf dem Host enthält nur explizite Hosts: `127.0.0.1:8643`, `localhost:8643`, `ho-workstation.tailcf82e4.ts.net:8446`. Zugangsschlüssel wurden nicht ausgegeben.
- Test ohne Token: HTTP 401. Authentifizierter HTTPS-MCP-Handshake mit dediziertem `cloud_reader`-Token: **PASS**, 15 Tools, `LOCAL_ONLY` verborgen. Wiederholte lokale Operator-/Worker-/Cloud-Rollenproben: **PASS**.
- Für echte externe ChatGPT-/Foundry-Anbindung ist ein gesonderter, öffentlich erreichbarer OAuth2.1/JWT/TLS-Resource-Server mit strikt `CLOUD_SAFE`-gefilterten Daten und getrennten Rollen notwendig. **Nicht bereitgestellt.**

## Nachweislich vorhandene, aber nur teilweise integrierte Quellen
- Google Sheets auf Drive: `00 — Operator Workbook System — Templates & Registers v0.1`, zuletzt am 06.11.2026 aktualisiert, sowie `HKM × HLS | Agent Taskboard & Quellvergleich | 2026-11-05`. Metadaten über autorisierten Connector gefunden.
- Local `hkm_reconciled` umfasst Snapshot-Daten. **Kein live kontinuierlicher Google-Sheets-API-Poller** auf dem Host verifiziert. Unterschiedliche Quellstände brauchen ein versioniertes Snapshot-Diff mit Hash und Änderungslog.
- Nextcloud: Datenschutzgefilterter CSV-Spiegel zu vorhandenem Desktop-Synchronisationsordner vorhanden; Dry-Run `exported=0`, weil keine Aufgaben explizit `CLOUD_SAFE` sind. Keine native Nextcloud Tasks/Deck-API-Synchronisation und keine bestätigte Server-Hochladung.
- ChatGPT: Chat-basierte Aufgaben sind noch nicht vollständig mit stabiler Conversation-Message-ID exportiert. Der Zugriff auf den Host ist derzeit über den verbundenen Desktop Commander möglich, nicht über einen installierten direkten Task-Hub-ChatGPT-Connector.

## Microsoft Foundry
- Azure CLI authentifiziert; read-only ermittelt: `tech-hls` / `proj-default` (North Europe) und `tech-hls-swedencentral` (Sweden Central). Kein bestehender Container-App-MCP-Endpunkt in der geprüften Ressourceliste.
- Keine neuen Azure-Ressourcen oder kostenpflichtige Deployments ausgelöst. Remote Foundry-MCP-Client nicht verbunden, da Tailscale Serve bewusst privat bleibt.

## Blocker und sichere Folgearbeiten
1. Echte OAuth2.1-Authentifizierung (Entra ID), JWT-Signatur und Resource-/Scope-Prüfung, HTTPS, Input-/Origin-/Host-Allowlisting, Secret-Rotation, Least Privilege; kein direkter Operator-/Admin-Token an Cloud-Dienste.
2. Native Google Sheets API/OAuth auf dem Host und regelmäßige signierte Snapshot-Diffs; bestehende Quellen niemals ungeprüft überschreiben. Chat-Capture braucht belegbare IDs.
3. Nextcloud Tasks/Deck API nur nach bestätigter Authentifizierung und Datenschutz-Abgleich. Kein Export von LOCAL_ONLY/TEAM.
4. Dispatcher-/Verifier-Läufe mit Ausführungsbudget, Watchdog, Laufzeit/Modellkostenbegrenzung und menschlicher Geschäftsfreigabe; `done` niemals aus Legacy-Status ableiten.
5. Backup-Key außer Haus sicher verwahren, automatische Restore-Kontrolle dokumentieren, Verschlüsselung/Retention und PostgreSQL-RLS prüfen.
6. Änderungen im derzeit modifizierten Worktree separat reviewen und ohne force/overwrite nach Git übernehmen.

## Bedienung
```powershell
cd C:\Users\wsAdmin\HLS-BusinessWorkspace\BUSINESS\03-Projekte\HKM-Task-Hub\services\hkm-task-hub
docker compose --profile board ps
.\.venv\Scripts\python.exe -m pytest -q
& .\scripts\Invoke-HKM-Dispatch.ps1 -DryRun
& .\scripts\Start-HKM-Codex.ps1 -CheckOnly
tailscale serve status
```
