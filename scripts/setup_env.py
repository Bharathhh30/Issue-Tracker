"""Cross-platform .env setup script — called by `make setup-env`.

Reads the generated RSA key pair from auth-service/private.pem and
auth-service/public.pem, then injects them into auth-service/.env and
project-service/.env (created from their respective .env.example files).
"""

import pathlib
import re
import sys


ROOT = pathlib.Path(__file__).parent.parent

AUTH_ENV_EXAMPLE = ROOT / "auth-service" / ".env.example"
AUTH_ENV = ROOT / "auth-service" / ".env"
PROJ_ENV_EXAMPLE = ROOT / "project-service" / ".env.example"
PROJ_ENV = ROOT / "project-service" / ".env"
PRIVATE_PEM = ROOT / "auth-service" / "private.pem"
PUBLIC_PEM = ROOT / "auth-service" / "public.pem"


def pem_to_single_line(path: pathlib.Path) -> str:
    """Read a PEM file and collapse newlines to \\n for .env storage."""
    return path.read_text().strip().replace("\n", "\\n")


def inject_env(src: pathlib.Path, dst: pathlib.Path, replacements: dict) -> None:
    """Copy src to dst and replace matching KEY=... lines with new values."""
    if not src.exists():
        print(f"WARNING: {src} not found — skipping.", file=sys.stderr)
        return
    text = src.read_text()
    for key, value in replacements.items():
        text = re.sub(
            rf"^{re.escape(key)}=.*",
            f'{key}="{value}"',
            text,
            flags=re.MULTILINE,
        )
    dst.write_text(text)
    print(f"  Created {dst.relative_to(ROOT)}")


def main() -> None:
    priv_esc = pem_to_single_line(PRIVATE_PEM) if PRIVATE_PEM.exists() else ""
    pub_esc = pem_to_single_line(PUBLIC_PEM) if PUBLIC_PEM.exists() else ""

    if not priv_esc or not pub_esc:
        print(
            "WARNING: RSA key pair not found — run 'make gen-keys' first.",
            file=sys.stderr,
        )

    print("Setting up auth-service/.env ...")
    inject_env(
        AUTH_ENV_EXAMPLE,
        AUTH_ENV,
        {"JWT_PRIVATE_KEY": priv_esc, "JWT_PUBLIC_KEY": pub_esc},
    )

    print("Setting up project-service/.env ...")
    inject_env(
        PROJ_ENV_EXAMPLE,
        PROJ_ENV,
        {"JWT_PUBLIC_KEY": pub_esc},
    )

    print("Done.")


if __name__ == "__main__":
    main()
