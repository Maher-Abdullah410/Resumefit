"""AES-256-GCM encryption at rest for sensitive resume text, photos, TOTP secrets, and proofs."""
import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

_NONCE_LEN = 12
_TEXT_PREFIX = "enc:v1:"


def _derive_key() -> bytes:
    """Return a 32-byte AES-256 key from ENCRYPTION_KEY (or fallback hash of JWT_SECRET in dev/test)."""
    settings = get_settings()
    raw = (settings.encryption_key or "").strip()
    if raw:
        # Support 32-byte URL-safe/standard base64 keys or arbitrary passphrase hashed to 256 bits
        try:
            decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
            if len(decoded) == 32:
                return decoded
        except Exception:
            pass
        return hashlib.sha256(raw.encode("utf-8")).digest()
    return hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()


def encrypt_bytes(plaintext: bytes) -> bytes:
    """Encrypt raw bytes using AES-256-GCM (nonce || ciphertext+tag)."""
    key = _derive_key()
    nonce = os.urandom(_NONCE_LEN)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce + ciphertext


def decrypt_bytes(blob: bytes) -> bytes:
    """Decrypt AES-256-GCM encrypted bytes."""
    if len(blob) <= _NONCE_LEN:
        raise ValueError("Encrypted payload is malformed")
    key = _derive_key()
    nonce, ciphertext = blob[:_NONCE_LEN], blob[_NONCE_LEN:]
    return AESGCM(key).decrypt(nonce, ciphertext, None)


def encrypt_text(plaintext: str) -> str:
    """Encrypt UTF-8 text and return an identifiable prefixed base64 string."""
    token = base64.urlsafe_b64encode(encrypt_bytes(plaintext.encode("utf-8"))).decode("ascii")
    return f"{_TEXT_PREFIX}{token}"


def decrypt_text(value: str) -> str:
    """Decrypt text encrypted by encrypt_text; returns plaintext unchanged if legacy unencrypted."""
    if not value or not value.startswith(_TEXT_PREFIX):
        return value
    raw = base64.urlsafe_b64decode(value[len(_TEXT_PREFIX):].encode("ascii"))
    return decrypt_bytes(raw).decode("utf-8")
