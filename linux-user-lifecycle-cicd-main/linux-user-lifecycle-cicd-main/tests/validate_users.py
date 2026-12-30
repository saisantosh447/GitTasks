#!/usr/bin/env python3

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "data" / "users.csv"

REQUIRED_FIELDS = {
    "username",
    "full_name",
    "state",
    "groups",
    "sudo_profile",
    "login_shell",
    "public_key_file",
}

VALID_STATES = {"present", "disabled", "absent"}
VALID_SUDO_PROFILES = {"none", "linux_admin"}
VALID_SHELLS = {"/bin/bash", "/bin/sh", "/sbin/nologin"}

errors = []
seen_users = set()

if not CSV_FILE.exists():
    print(f"ERROR: CSV file not found: {CSV_FILE}")
    sys.exit(1)

with CSV_FILE.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    if not reader.fieldnames:
        print("ERROR: CSV has no header")
        sys.exit(1)

    missing_fields = REQUIRED_FIELDS - set(reader.fieldnames)

    if missing_fields:
        errors.append(f"Missing CSV columns: {missing_fields}")

    for line_number, user in enumerate(reader, start=2):

        username = user.get("username", "").strip()
        full_name = user.get("full_name", "").strip()
        state = user.get("state", "").strip()
        groups = user.get("groups", "").strip()
        shell = user.get("login_shell", "").strip()
        sudo_profile = user.get("sudo_profile", "").strip()
        key_file = user.get("public_key_file", "").strip()

        # Validate username
        if not re.fullmatch(r"[a-z_][a-z0-9_-]*[$]?", username):
            errors.append(
                f"Line {line_number}: Invalid username '{username}'"
            )

        # Prevent duplicate user records
        if username in seen_users:
            errors.append(
                f"Line {line_number}: Duplicate username '{username}'"
            )

        seen_users.add(username)

        # Validate lifecycle state
        if state not in VALID_STATES:
            errors.append(
                f"Line {line_number}: Invalid state '{state}'"
            )

        # Validate full name
        if not full_name:
            errors.append(
                f"Line {line_number}: Full name cannot be empty"
            )

        # Validate groups
        if not groups:
            errors.append(
                f"Line {line_number}: Groups cannot be empty"
            )

        # Validate login shell
        if shell not in VALID_SHELLS:
            errors.append(
                f"Line {line_number}: Invalid shell '{shell}'"
            )

        # Validate sudo profile
        if sudo_profile not in VALID_SUDO_PROFILES:
            errors.append(
                f"Line {line_number}: Invalid sudo profile '{sudo_profile}'"
            )

        # Validate SSH public key
        # Key is required for present and disabled users.
        # Key is optional for absent users.
        if state in {"present", "disabled"} and not key_file:
            errors.append(
                f"Line {line_number}: Public key file is required for state '{state}'"
            )

        # Validate key file when provided
        if key_file:

            key_path = (ROOT / key_file).resolve()

            if not key_path.is_relative_to(ROOT.resolve()):
                errors.append(
                    f"Line {line_number}: Key path outside repository"
                )

            elif not key_path.is_file():
                errors.append(
                    f"Line {line_number}: Public key file not found: {key_file}"
                )

            else:
                key_content = key_path.read_text(
                    encoding="utf-8"
                ).strip()

                if state in {"present", "disabled"}:

                    if not key_content.startswith(
                        ("ssh-ed25519 ", "ssh-rsa ", "ecdsa-sha2-")
                    ):
                        errors.append(
                            f"Line {line_number}: Invalid SSH public key format"
                        )

                    if "PRIVATE KEY" in key_content:
                        errors.append(
                            f"Line {line_number}: Private key material detected"
                        )

if errors:
    print("CSV validation FAILED:")

    for error in errors:
        print(f" - {error}")

    sys.exit(1)

print("CSV validation PASSED")
