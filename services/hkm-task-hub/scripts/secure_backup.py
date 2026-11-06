"""HKM PostgreSQL backup envelope: AES-256-GCM, key kept outside backup folder.
Keep a separate offline recovery copy of .runtime/backup.key.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import secrets
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC=b"HKM-TASK-HUB-BACKUP-V1\n"
AAD=b"HKM Task Hub PostgreSQL v1"
ROOT=Path(__file__).resolve().parents[1]
KEY=ROOT/".runtime"/"backup.key"

def get_key():
    if not KEY.exists():
        KEY.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(KEY,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"wb") as out:
            out.write(secrets.token_bytes(32))
    key=KEY.read_bytes()
    if len(key)!=32:
        raise ValueError("Invalid backup key: need 32-byte local key")
    return key

def decrypt(blob):
    if not blob.startswith(MAGIC):
        raise ValueError("Invalid backup envelope")
    raw=blob[len(MAGIC):]
    if len(raw)<12+16:
        raise ValueError("Truncated encrypted backup")
    return AESGCM(get_key()).decrypt(raw[:12],raw[12:],AAD)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["encrypt","verify","decrypt"])
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if not a.input.is_file():
        raise SystemExit("Missing input file")
    if a.action=="encrypt":
        if a.output is None or a.output.exists():
            raise SystemExit("Fresh output path required, overwrite refused")
        clear=a.input.read_bytes()
        if not clear.startswith(b"PGDMP"):
            raise SystemExit("Not a PostgreSQL custom-format dump")
        nonce=secrets.token_bytes(12)
        envelope=MAGIC+nonce+AESGCM(get_key()).encrypt(nonce,clear,AAD)
        with a.output.open("xb") as f:
            f.write(envelope)
        assert decrypt(a.output.read_bytes())==clear
    else:
        clear=decrypt(a.input.read_bytes())
        if not clear.startswith(b"PGDMP"):
            raise ValueError("Decrypted dump format invalid")
        if a.action=="decrypt":
            if a.output is None or a.output.exists():
                raise SystemExit("Fresh output path required")
            with a.output.open("xb") as f:
                f.write(clear)
    print(json.dumps({"action":a.action,"integrity":True,
        "plaintext_sha256":hashlib.sha256(clear).hexdigest(),
        "bytes":len(clear),"key_material_exposed":False}))

if __name__=="__main__":
    main()
