"""Optional multi-user authentication and private-document ownership."""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
from pathlib import Path

from fastapi import HTTPException

from .documents import UPLOAD_PREFIX

ITERATIONS = 600_000


def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, count, salt, expected = stored.split("$")
        if algorithm != "pbkdf2_sha256" or not 100_000 <= int(count) <= 2_000_000:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(count))
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


class AccessControl:
    def __init__(self, private_dir: str):
        self.users_path = os.environ.get("VAULTWISE_USERS_FILE")
        self.owners_path = Path(private_dir) / "owners.json"
        self._lock = threading.RLock()
        self.users = json.loads(Path(self.users_path).read_text(encoding="utf-8")) if self.users_path else None
        if self.users is not None and not self.users:
            raise ValueError("VAULTWISE_USERS_FILE must contain at least one user")

    def authenticate(self, authorization: str | None) -> str | None:
        if self.users is None:
            return None
        try:
            scheme, encoded = (authorization or "").split(" ", 1)
            if scheme.lower() != "basic":
                raise ValueError
            username, password = base64.b64decode(encoded, validate=True).decode().split(":", 1)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(401, "sign in required", headers={"WWW-Authenticate": "Basic"}) from None
        record = self.users.get(username, {})
        if not verify_password(password, record.get("password_hash", "")):
            raise HTTPException(401, "invalid credentials", headers={"WWW-Authenticate": "Basic"})
        return username

    def is_admin(self, username: str | None) -> bool:
        return self.users is None or bool(self.users.get(username, {}).get("admin"))

    def _owners(self) -> dict[str, str]:
        return json.loads(self.owners_path.read_text(encoding="utf-8")) if self.owners_path.exists() else {}

    def set_owner(self, doc_id: str, username: str | None) -> None:
        if username is None:
            return
        with self._lock:
            owners = self._owners()
            owners[doc_id] = username
            self.owners_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.owners_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(owners), encoding="utf-8")
            temporary.replace(self.owners_path)

    def remove_owner(self, doc_id: str) -> None:
        with self._lock:
            owners = self._owners()
            owners.pop(doc_id, None)
            if self.owners_path.exists():
                self.owners_path.write_text(json.dumps(owners), encoding="utf-8")

    def allowed(self, doc_id: str, username: str | None) -> bool:
        if self.users is None or not doc_id.startswith(UPLOAD_PREFIX):
            return True
        return self._owners().get(doc_id) == username or self.is_admin(username)

    def require_document(self, doc_id: str, username: str | None) -> None:
        if not self.allowed(doc_id, username):
            raise HTTPException(404, "document not found")


def add_user(path: Path, username: str, password: str, admin: bool = False) -> None:
    if not re.fullmatch(r"[a-z][a-z0-9_-]{2,31}", username):
        raise ValueError("username must be 3-32 lowercase letters, numbers, _ or -")
    users = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    users[username] = {"password_hash": password_hash(password), "admin": admin}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(users, indent=2), encoding="utf-8")
    temporary.replace(path)
