# HKM Task Hub — zentraler Task-Store & MCP-Gateway

**Stand: implementiertes, lokal getestetes MVP — keine Behauptung einer Installation auf der HO-Workstation.**

Der Task Hub ist der einzige beschreibbare Task-Store. ChatGPT, Codex, lokale HLS-Worker und Microsoft Foundry arbeiten als Clients bzw. Executors über MCP. Eine unveränderte Quelle (`source_system` + `source_ref`) erzeugt höchstens eine Inbox-Aufgabe. Der Store führt ein Audit-Log und sperrt den Status `done` für ausführende Agenten.

## Architektur

```text
Chats / Codex / Nextcloud / manuelle Captures
                    |
             MCP task_capture
                    v
        HKM Task Hub :8643 (loopback)
        +--------------------------+
        | Inbox: unread / seen     |
        | Router & delegation      |
        | Assigned executor        |
        | Evidence -> review       |
        | Independent verifier     |
        +-------------+------------+
                      |
             PostgreSQL 16 (private network)
                      |
                audit + tasks
```

## Sofortstart (auf der autorisierten HO-Workstation)

Voraussetzung: Docker Desktop mit Compose v2, Python 3.11+ und **ein freier Port 8643**. Im Projektverzeichnis:

```powershell
python scripts/bootstrap_env.py
# Die .env-Datei enthält geheime Tokens; weder committen noch in einen Chat kopieren.
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 mcp
```

Der MCP-Endpunkt lautet `http://127.0.0.1:8643/mcp` **nur für Clients auf der Workstation**. Für Codex/ChatGPT/Foundry außerhalb des Hostsystems ist eine autorisierte, authentifizierte Remote-Verbindung nötig; kein öffentliches Portforwarding einrichten. Die erzeugten Tokens stehen in `.env`, gelten als Secrets und werden **nicht** durch ChatGPT automatisch verteilt.

Für die Web-Übersicht (ebenfalls nur lokal):

```powershell
docker compose --profile board up -d board
# Browser: http://127.0.0.1:8645
```

Der Nutzer trägt den `HKM_OPERATOR_TOKEN` (oder einen Read-Only-Token) im Browser ein; er bleibt im flüchtigen Arbeitsspeicher des Tabs, wird nicht persistiert.

## Tools und Workflow

| Phase | Tool | Wer darf? | Ergebnis |
|---|---|---|---|
| Capture | `task_capture` / `task_create` | operator / admin | `inbox`, `unread`, standardmäßig `LOCAL_ONLY` |
| Lesen | `task_list`, `task_get`, `task_audit` | alle, nach Sensitivitätsklasse | aktueller Stand |
| Sichtung | `task_ack` | operator / admin | `seen` / `needs_discussion` |
| Planung | `task_update`, `task_delegate` | operator / admin | zugewiesen, `ready` |
| Durchführung | `task_claim` | zugewiesener Worker | `running` |
| Evidenz | `task_submit` | zugewiesener Worker | `review`, nie `done` |
| Verifikation | `task_verify` | **nur verifier** | `done` oder `changes_needed` |

`task_verify` fordert einen konkreten unabhängigen Prüfverweis und Begründung; das Tool selbst führt **keine Shell-Befehle, Builds oder Tests** aus. Der Prüfer muss die Evidenz tatsächlich unabhängig validieren. Ein Text `PASS` allein ist kein automatischer Test.

### Sensitivität

- `LOCAL_ONLY` (Standard): private Unterlagen, Finanzen, Schulden, Daten ohne Freigabe. Nie sichtbar für Cloud-Rollen.
- `TEAM`: lokal in einer berechtigten Umgebung nutzbar; ebenso nie sichtbar für Cloud-Rollen.
- `CLOUD_SAFE`: **explizit** vom Operator freigegeben; Cloud-Rollen können lesen bzw. eine zugewiesene Arbeit ausführen. Nicht allein anhand des Namens automatisch als Cloud-sicher betrachten.

Finanzen werden nicht synchronisiert. `source_system=private_finance` kann nicht an Cloud delegiert werden. Cloud wird nur mit einem dedizierten `HKM_CLOUD_*`-Token verbunden, nie mit Operator/Admin-Tokens.

### Identität und Rechte

Die Token-Authentifizierung verwendet für das lokale MVP vorab generierte Bearer Tokens. Das vom SDK geforderte `HKM_AUTH_ISSUER_URL=https://auth.invalid` ist **kein OAuth-Provider**, sondern ein expliziter, nicht funktionsfähiger Platzhalter im Discovery-Metadokument. Deshalb funktionieren Clients nur mit manuell konfiguriertem Bearer Token. Für öffentlich erreichbare produktive Clients: Entra/Keycloak oder einen anderen echten OAuth-Provider mit Signatur-/Audience-Prüfung einsetzen; danach öffentliches TLS, erlaubte Hostnamen und Origin-Listen sowie Datenbank-RLS ergänzen.

### Ausstehende externe Schritte

1. Workstation online bringen; Compose nur nach Ports-/Volume-Konfliktprüfung starten.
2. Erste echte Inbox-Einträge aus Chats, Sheets, Codex und Nextcloud **mit belegbaren `source_ref`** importieren. Es ist kein rückwirkender Vollimport implementiert.
3. Authentifizierte lokale MCP-Clients mit jeweils ihrem Rollen-Token einrichten.
4. Verifier-Agent mit eigenen tatsächlichen Test-/Diff-Prüfungen verbinden, erst dann automatische Freigaben erwägen.
5. Nach Sicherheitsprüfung Cloud-Safe-MCP-Proxy und Foundry Agent Framework anbinden. Kein Cloud-Endpoint ist ab Werk veröffentlicht.

## Lokal testen

```bash
python -m pip install "SQLAlchemy>=2.0,<2.1" pytest
python -m pytest -q
python -m compileall -q hkm_task_hub tests
```

Der Python-Unit-Test verwendet SQLite **ausschließlich als isoliertes Test-Backend**. Produktionsdaten liegen in PostgreSQL. SQLite-Testläufe beweisen nicht die Docker- oder Remote-MCP-Integration.

## Grenzen des MVP

Kein automatischer ChatGPT-/Codex-/Nextcloud-Import; keine vorhandenen Kunden-/Finanzdaten übernommen; kein verifizierter HO-Workstation-Deploy; keine öffentlichen Cloud-Zugänge; keine DB-Migrationsstrategie über das anfängliche Schema hinaus; keine Backups/Restore-Tests automatisch aktiviert. Ohne diese Schritte handelt es sich nicht um eine produktionsreife Komplettintegration. Es werden keine bestehenden HLS-Container verändert.
