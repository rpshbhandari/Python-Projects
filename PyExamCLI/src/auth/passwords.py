import hashlib
import hmac
import os

# scrypt cost settings. They are stored with each hash, so they can be raised later.
N, R, P = 2**14, 8, 1


def hash_password(password: str) -> str:
    """Hash a password with scrypt and a random salt."""
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P)
    return f"scrypt${N}${R}${P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash."""
    if needs_rehash(stored):
        # Databases made by earlier versions hold plain SHA-256
        return hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(), stored)
    _, n, r, p, salt, digest = stored.split("$")
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
    return hmac.compare_digest(actual.hex(), digest)


def needs_rehash(stored: str) -> bool:
    return not stored.startswith("scrypt$")
