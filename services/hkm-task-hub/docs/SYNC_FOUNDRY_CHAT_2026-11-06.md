# HKM Task Hub · ChatGPT / Google Sheets / Foundry Integration · 06.11.2026

## Was auf der HO-Workstation wirklich ausgeführt und getestet wurde
- Bestand: isoliertes PostgreSQL 16, MCP, Taskboard (alle Container running/healthy). Alle 17 lokalen pytest-Tests bestanden. Cloud-MCP-Reader-Filter separat mit `scripts/mcp_transport.py` bestanden.
- Live-Quelle 1: Google Drive Spreadsheet `1pNSlmcA3KkZbCY8OCxmJHAWkJzIYTysjPWSdhf4G2-A`, Tab `AGENT_TASKS`: 356 valide Quellpositionen.
- Live-Quelle 2: Spreadsheet `1ANXxlxohQHyEP5BZotv7477P-qO-2rO2nV5l_w2sv1k`, Tab `TASKS`: 220 valide Quellpositionen.
- Zusammen 576 Sheets-Positionen / 357 eindeutige IDs / 219 Überschneidungen. Ein abweichender Titel zwischen den Sheets (`TASK-HKM-PREISS-20261105`) bleibt Konflikt, ohne Auto-Korrektur.
- Dritte Quelle: alte HKM-Agentenfirma SQLite **read-only** über `scripts/export_legacy.py`: 56 Zeilen. Drei-Quellen-Reconciliation: 632 Positionen, 360 eindeutige IDs, 272 Cross-Source-Überschneidungen, 359 bereits vorhanden, 0 neu, 1 Konflikt.
- 356 Unterschiede an bestehenden `description`/`acceptance_criteria` protokolliert (303 Beschreibung, 138 Abnahmekriterien, teils überlappend). Bestehende Datensätze **nicht** automatisch überschrieben.
- Snapshot-Dateien und Berichte nur im privaten Ordner `.local/imports`, zusätzliche interne Berichte unter `.runtime/sheet_snapshots`; alle neu erfassten Quellen `LOCAL_ONLY`. Google-Sheets-Originaldateien unverändert.
- Bereits vorhandene ChatGPT Automation `HKM Sheets Task-Hub Sync`: täglich 17 Uhr Europe/Berlin, aktiviert. Sofortlauf im ChatGPT-Thread am 06.11.2026 ausgeführt (keine separate zweite Automation angelegt). Voraussetzung ist Online-Workstation und gültiger Google-Drive-Connector.

## ChatGPT-Archiv-Import
- `scripts/chatgpt_export_capture.py`: lokaler, konservativer Parser des offiziellen `conversations.json` oder ChatGPT-Export ZIP; idempotente `conversation_id:message_id`-IDs, Benutzernachrichten als ungeprüfte `LOCAL_ONLY` Inbox-Kandidaten. Selftest bestanden. Keine Session-Cookies und kein inoffizielles ChatGPT-Scraping.
- `scripts/chatgpt_export_sync.py`: Import-Watcher mit Hash-Belegen, manueller ZIP-Übergabe, Docker-Import und idempotenten Receipts. Verarbeitungsordner sind NTFS-restriktiv (`wsAdmin`/SYSTEM).
- Windows-Task `HKM-TaskHub-ChatGPT-Export`: stündlich, als `wsAdmin` mit interaktiver Anmeldung; letzter manueller Test `Last Result: 0`.
- Der offizielle ZIP-Export wurde in den geprüften Quellordnern **nicht gefunden**; 0 reale Chats importiert. Ein offizieller ChatGPT-Export muss vom Kontoinhaber über Settings > Data Controls > Export heruntergeladen und in `.local/chatgpt_exports` gelegt werden. Es existiert keine verifizierte vollständige Live-ChatGPT-History-API-Anbindung.
- Ohne Export wartet der Watcher nur, kein Zugriff auf ChatGPT-Konto.

## Microsoft Foundry
- Azure CLI auf dem Host authentifiziert; bestätigte Ressourcen: `tech-hls` (North Europe) mit `gpt-6-astra` und `tech-hls-swedencentral` mit Modell-Deployments, darunter `gpt-6-sol`.
- North Europe Responses-V1-Endpunkte ergaben HTTP 404; Sweden Central Azure OpenAI Responses-V1 auf `https://tech-hls-swedencentral.openai.azure.com/openai/v1/responses` erfolgreich.
- `scripts/foundry_local_bridge.py --smoke`: **PASS** für `gpt-6-sol`, Eingabe 19 Tokens, Ausgabe 7 Tokens, nur synthetischer Prompt, keine Kundendaten.
- `scripts/foundry_e2e_test.py`: **PASS**. Ein synthetischer `CLOUD_SAFE`-Task wurde über den zentralen MCP-Router an `cloud_worker`/`foundry` delegiert, als Entwurf abgearbeitet, SHA256-gesichert und über separaten Verifier-/MCP-Aufruf als **synthetischer** Integrationstest abgeschlossen.
- Produktions-Bridge startet standardmäßig **nicht** autonom. `--run-one` erfordert ausdrücklich `HKM_FOUNDRY_ENABLE_EXECUTION=1`, eine schon durch Operator delegierte Aufgabe mit `CLOUD_SAFE`, `owner=cloud_worker`, `route=foundry`, und prüft auf potenzielle Secrets. Keine Übernahme von `LOCAL_ONLY`-Inhalten in Cloud-Prompts; keine automatische Business-Freigabe.
- Dies ist eine **lokale Foundry-Modell-/Executor-Bridge**, **keine** Registrierung einer remote MCP-Toolbox im verwalteten Foundry Agent Service. Letzteres benötigt eine eigenständige gesicherte Netzwerk-/OAuth-/VNet-Lösung; nicht öffentlich freigeschaltet.

## Betrieb und weitere Sicherheitsgrenzen
- Board nur auf `127.0.0.1:8645`, MCP lokal auf `127.0.0.1:8643`, Tailscale Serve `https://ho-workstation.tailcf82e4.ts.net:8446/mcp` weiter ausschließlich tailnet-intern.
- Keine Zugangsschlüssel im Git-Repository; `.env`, `.runtime`, `.local` und virtuelle Umgebungen ignoriert.
- Die ChatGPT-Schedule ist nur bei aktiver wsAdmin-Session verfügbar (Windows „Interactive only“); kein headless always-on ChatGPT-Account-Zugriff.
- Azure-Modellaufrufe können abrechenbare Tokens verursachen, daher keine unbegrenzte automatisierte Foundry-Jobplanung.
- Nächste Sicherheitsarbeiten: echte OAuth2.1/JWT/TLS-Cloud-Authentifizierung, Source-Snapshot-Delta-Tracking, Google Sheets service OAuth auf dem Host oder verlässliche Nutzung der bestehenden ChatGPT-Automation, unabhängiger fachlicher Verifier für echte Geschäftsergebnisse.
