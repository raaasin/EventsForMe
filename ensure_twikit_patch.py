#!/usr/bin/env python3

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


# Patch definitions (single edit section)
PATCH_TARGET_MODULE = "twikit.x_client_transaction.transaction"

PATCH_MARKERS = (
    "ON_DEMAND_HASH_PATTERN = r',{}:\"([0-9a-f]+)\"'",
    "chunk_index = on_demand_match.group(1)",
    "file_hash_match = re.search(",
    "key_byte_indices.append(item.group(1))",
)

OLD_ON_DEMAND_FILE_REGEX = '''ON_DEMAND_FILE_REGEX = re.compile(
    r"""['|\\"]{1}ondemand\\.s['|\\"]{1}:\\s*['|\\"]{1}([\\w]*)['|\\"]{1}""", flags=(re.VERBOSE | re.MULTILINE))'''

NEW_ON_DEMAND_FILE_REGEX = """ON_DEMAND_FILE_REGEX = re.compile(
    r',(\\d+):["\\']ondemand\\.s["\\']', flags=(re.VERBOSE | re.MULTILINE)
)"""

HASH_INSERTION_ANCHOR = "\nINDICES_REGEX = re.compile("
HASH_INSERTION_TEXT = (
    "\nON_DEMAND_HASH_PATTERN = r',{}:\"([0-9a-f]+)\"'\nINDICES_REGEX = re.compile("
)

OLD_INDICES_REGEX = '''INDICES_REGEX = re.compile(
    r"""(\\(\\w{1}\\[(\\d{1,2})\\],\\s*16\\))+""", flags=(re.VERBOSE | re.MULTILINE))'''

NEW_INDICES_REGEX = r'INDICES_REGEX = re.compile(r"\[(\d+)\],\s*16")'

OLD_GET_INDICES_BLOCK = """        on_demand_file = ON_DEMAND_FILE_REGEX.search(str(response))
        if on_demand_file:
            on_demand_file_url = f"https://abs.twimg.com/responsive-web/client-web/ondemand.s.{on_demand_file.group(1)}a.js"
            on_demand_file_response = await session.request(method="GET", url=on_demand_file_url, headers=headers)
            key_byte_indices_match = INDICES_REGEX.finditer(
                str(on_demand_file_response.text))
            for item in key_byte_indices_match:
                key_byte_indices.append(item.group(2))"""

NEW_GET_INDICES_BLOCK = """        on_demand_match = ON_DEMAND_FILE_REGEX.search(str(response))
        if on_demand_match:
            chunk_index = on_demand_match.group(1)
            file_hash_match = re.search(
                ON_DEMAND_HASH_PATTERN.format(chunk_index), str(response)
            )
            if file_hash_match:
                file_hash = file_hash_match.group(1)
                on_demand_file_url = f"https://abs.twimg.com/responsive-web/client-web/ondemand.s.{file_hash}a.js"
                on_demand_file_response = await session.request(
                    method="GET", url=on_demand_file_url, headers=headers
                )
                key_byte_indices_match = INDICES_REGEX.finditer(
                    str(on_demand_file_response.text)
                )
                for item in key_byte_indices_match:
                    key_byte_indices.append(item.group(1))"""


def locate_target_file() -> Path:
    spec = importlib.util.find_spec(PATCH_TARGET_MODULE)
    if spec is None or spec.origin is None:
        raise RuntimeError(
            f"Could not locate {PATCH_TARGET_MODULE!r}. Run `uv sync` first."
        )
    return Path(spec.origin)


def is_patched(content: str) -> bool:
    return all(marker in content for marker in PATCH_MARKERS)


def apply_patch(content: str) -> tuple[str, bool, list[str]]:
    updated = content
    missing_blocks: list[str] = []

    if OLD_ON_DEMAND_FILE_REGEX in updated:
        updated = updated.replace(OLD_ON_DEMAND_FILE_REGEX, NEW_ON_DEMAND_FILE_REGEX, 1)
    elif NEW_ON_DEMAND_FILE_REGEX not in updated:
        missing_blocks.append("ON_DEMAND_FILE_REGEX")

    if "ON_DEMAND_HASH_PATTERN" not in updated:
        if HASH_INSERTION_ANCHOR in updated:
            updated = updated.replace(HASH_INSERTION_ANCHOR, HASH_INSERTION_TEXT, 1)
        else:
            missing_blocks.append("ON_DEMAND_HASH_PATTERN insertion")

    if OLD_INDICES_REGEX in updated:
        updated = updated.replace(OLD_INDICES_REGEX, NEW_INDICES_REGEX, 1)
    elif NEW_INDICES_REGEX not in updated:
        missing_blocks.append("INDICES_REGEX")

    if OLD_GET_INDICES_BLOCK in updated:
        updated = updated.replace(OLD_GET_INDICES_BLOCK, NEW_GET_INDICES_BLOCK, 1)
    elif NEW_GET_INDICES_BLOCK not in updated:
        missing_blocks.append("get_indices on_demand block")

    return updated, updated != content, missing_blocks


def main() -> int:
    try:
        target_file = locate_target_file()
        content = target_file.read_text(encoding="utf-8")
    except Exception as exc:  # pragma: no cover
        print(f"failed: {exc}")
        return 1

    if is_patched(content):
        print("already patched")
        return 0

    updated, changed, missing_blocks = apply_patch(content)
    if changed and is_patched(updated):
        target_file.write_text(updated, encoding="utf-8")
        print("patch applied")
        return 0

    if not is_patched(content):
        print(
            "failed: expected twikit blocks not found and patch markers are absent. "
            "Update patch constants in ensure_twikit_patch.py to match the installed "
            f"twikit source at {target_file}. Missing: {', '.join(missing_blocks) or 'unknown'}"
        )
        return 1

    print("failed: unable to verify patch state")
    return 1


if __name__ == "__main__":
    sys.exit(main())
