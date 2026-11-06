"""Create a single private .env; refuses to overwrite any existing configuration."""
from pathlib import Path
import os
import secrets

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if path.exists():
    raise SystemExit("Refusing to overwrite existing .env")
vars = ["HKM_DB_PASSWORD", "HKM_ADMIN_TOKEN", "HKM_OPERATOR_TOKEN", "HKM_WORKER_TOKEN",
        "HKM_VERIFIER_TOKEN", "HKM_CLOUD_WORKER_TOKEN", "HKM_CLOUD_READER_TOKEN"]
contents = "\n".join(f"{k}={secrets.token_urlsafe(48)}" for k in vars) + "\n"
contents += "HKM_PUBLIC_MCP_URL=http://127.0.0.1:8643/mcp\n"
contents += "HKM_AUTH_ISSUER_URL=https://auth.invalid\n"
contents += "HKM_ALLOWED_HOSTS=\nHKM_ALLOWED_ORIGINS=\n"
fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write(contents)
print(f"Created {path} with 7 random secrets. Keep it local; do not commit it.")
