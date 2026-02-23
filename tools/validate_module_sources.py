#!/usr/bin/env python3
"""Validate that every Terraform module call matches its module-lock.json entry.

Rules enforced
--------------
1. Each envs/<env>/main.tf must contain exactly one module "networking" block.
2. The source must reference tf-mod-networking via a relative path that includes
   a version directory (e.g. ``../../tf-mod-networking/versions/v1``).
3. A sibling module-lock.json must exist with a matching entry.
4. The version directory in the Terraform source must be consistent with the
   ref recorded in the lock file (e.g. ``versions/v1`` ↔ ``v1.0.0``).
"""

import json
import os
import re
import sys

ENVS_DIR = os.path.join(os.path.dirname(__file__), "..", "envs")

# Regex to pull module name and source from an HCL module block.
MODULE_BLOCK_RE = re.compile(
    r'module\s+"(?P<name>[^"]+)"\s*\{[^}]*source\s*=\s*"(?P<source>[^"]+)"',
    re.DOTALL,
)

# Extract the version directory suffix from a source path, e.g. "versions/v1".
VERSION_DIR_RE = re.compile(r"versions/(?P<ver>v\d+)\s*$")


def _extract_modules(tf_path: str):
    """Return list of (name, source, version_dir) tuples found in a .tf file."""
    with open(tf_path) as fh:
        content = fh.read()
    results = []
    for m in MODULE_BLOCK_RE.finditer(content):
        name = m.group("name")
        source = m.group("source")
        ver_match = VERSION_DIR_RE.search(source)
        version_dir = ver_match.group("ver") if ver_match else None
        results.append((name, source, version_dir))
    return results


def _ref_matches_version_dir(ref: str, version_dir: str) -> bool:
    """Check that a lock-file ref like 'v1.0.0' matches a dir like 'v1'."""
    return ref.startswith(version_dir + ".")


def _load_lock(lock_path: str):
    with open(lock_path) as fh:
        return json.load(fh)


def validate():
    errors = []
    env_dirs = sorted(
        d
        for d in os.listdir(ENVS_DIR)
        if os.path.isdir(os.path.join(ENVS_DIR, d))
    )

    if not env_dirs:
        errors.append("No environment directories found under envs/")

    for env in env_dirs:
        env_path = os.path.join(ENVS_DIR, env)
        tf_path = os.path.join(env_path, "main.tf")
        lock_path = os.path.join(env_path, "module-lock.json")

        # --- main.tf checks ---
        if not os.path.isfile(tf_path):
            errors.append(f"[{env}] Missing main.tf")
            continue

        modules = _extract_modules(tf_path)
        networking = [m for m in modules if m[0] == "networking"]

        if len(networking) == 0:
            errors.append(f'[{env}] No module "networking" found in main.tf')
            continue
        if len(networking) > 1:
            errors.append(
                f'[{env}] Multiple module "networking" blocks in main.tf'
            )

        _, source, version_dir = networking[0]

        if "tf-mod-networking" not in source:
            errors.append(
                f"[{env}] module networking source does not reference "
                f"tf-mod-networking: {source}"
            )

        if version_dir is None:
            errors.append(
                f"[{env}] module networking source has no version directory: {source}"
            )

        # --- lock file checks ---
        if not os.path.isfile(lock_path):
            errors.append(f"[{env}] Missing module-lock.json")
            continue

        lock = _load_lock(lock_path)
        lock_modules = lock.get("modules", {})
        if "networking" not in lock_modules:
            errors.append(
                f'[{env}] module-lock.json missing "networking" entry'
            )
            continue

        lock_entry = lock_modules["networking"]
        lock_ref = lock_entry.get("ref")

        if lock_ref is None:
            errors.append(
                f"[{env}] module-lock.json networking entry missing ref"
            )
        elif version_dir and not _ref_matches_version_dir(lock_ref, version_dir):
            errors.append(
                f"[{env}] ref mismatch: main.tf uses {version_dir}, "
                f"module-lock.json has {lock_ref}"
            )

    if errors:
        print("Module-source validation FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  ✗ {e}", file=sys.stderr)
        sys.exit(1)
    else:
        print("Module-source validation passed.")


if __name__ == "__main__":
    validate()
