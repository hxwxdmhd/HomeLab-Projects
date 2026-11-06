# Sicherheits- und Betriebsregeln

1. `.env` nicht in Git, Chat, Logs oder Ticket-Diskussionen posten. Tokens mindestens 32 zufällige Zeichen; Bootstrap erzeugt 48-byte URL-safe Tokens.
2. Compose bindet `mcp` und optional `board` **ausschließlich an 127.0.0.1**. Postgres hat keinen Host-Port. Kein unsicheres Tailscale-Funnel-/WAN-Portforwarding.
3. Remote MCP **erst** nach OAuth 2.1/JWT-Audience-Prüfung, TLS, least-privilege Token und Network-Audit. Der statische Bearer-Key-Ansatz ist ausschließlich für lokale Entwicklung bzw. vertrauenswürdige interne Clients gedacht.
4. Cloud-Rollen erhalten ausschließlich `CLOUD_SAFE`; neu erfasste Texte bleiben `LOCAL_ONLY`. Explizite Freigabe statt Keyword-Heuristik.
5. Ausführungsagent darf keinen `done`-Status setzen; nur die gesonderte Verifier-Rolle. Verifier muss den echten Test/Log/Diff außerhalb des Textbelegs ausführen bzw. prüfen. Ein von LLM erfundener `check_ref` wäre eine unerkannte Falschaussage; der Store allein kann das nicht beweisen.
6. Eigenständige Backups der PostgreSQL-Daten und **regelmäßige Restore-Proben** einrichten, bevor echte Aufgaben importiert werden. Beispiel: `docker compose exec -T postgres pg_dump -U hkm -d hkm_tasks > backup.sql`, nur auf verschlüsseltem lokalen Storage; keine Cloud-Uploads.
7. SQLAlchemy `create_all` ist nur Initial-Setup. Für Schemaänderungen später Alembic-Migrationen, Testumgebung und Rollback-Plan einsetzen.
8. Rollen werden aus verifiziertem Bearer-Token bestimmt, nicht aus Tool-Argumenten oder aus einem behaupteten Chat-Absender. Tokens nicht an mehrere Executor-Instanzen teilen, wenn eine genaue Identitätszuordnung verlangt wird.
9. Die DB besitzt aktuell **keine Row-Level-Security**. Vollständige Cloud-Sandbox erst nach getrennten DB-Rollen/RLS/Redaction-Layer freigeben.
10. Die Auth-Discovery im statischen Token-MVP ist **keine** funktionsfähige OAuth-Login-Seite; kompatible Clients müssen vorher manuell ein Bearer Token erhalten.
