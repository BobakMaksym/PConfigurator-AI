from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes

from app.config.settings import PASSWORD_HASH_ITERATIONS


def hash_password(password: str) -> str:
    salt = token_bytes(16)
    hashed = pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_HASH_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${salt.hex()}${hashed.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(iterations) != PASSWORD_HASH_ITERATIONS:
            return False
        salt_bytes = bytes.fromhex(salt)
        expected_bytes = bytes.fromhex(expected)
    except (ValueError, TypeError, AttributeError):
        return False
    if len(salt_bytes) != 16 or len(expected_bytes) != 32:
        return False
    actual = pbkdf2_hmac("sha256", password.encode(), salt_bytes, PASSWORD_HASH_ITERATIONS)
    return compare_digest(actual, expected_bytes)
