"""bcrypt password hashing and constant-time verification."""

import bcrypt

_ROUNDS = 12


def hash_password(plain: str) -> str:
    """Hash a plain-text password with bcrypt at cost 12.

    Args:
        plain: The raw password string from the registration request.

    Returns:
        A bcrypt hash string safe to store in the database.
    """
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=_ROUNDS)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash.

    Uses bcrypt.checkpw for constant-time comparison — prevents timing-based
    enumeration of valid passwords (OWASP A07).

    Args:
        plain: The raw password string from the login request.
        hashed: The bcrypt hash retrieved from the database.

    Returns:
        True if the password matches, False otherwise.
    """
    return bcrypt.checkpw(plain.encode(), hashed.encode())
