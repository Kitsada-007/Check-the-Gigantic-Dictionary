"""Check a password against HIBP using the Pwned Passwords range API."""

from __future__ import annotations

import re
import argparse
import sys
from collections.abc import Callable
from getpass import getpass
from hashlib import sha1
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/"
USER_AGENT = "hibp-k-anonymity-checker/1.0"
REQUEST_TIMEOUT_SECONDS = 10
MAX_RESPONSE_BYTES = 100_000
HASH_PREFIX_PATTERN = re.compile(r"[0-9A-Fa-f]{5}\Z")
HASH_SUFFIX_PATTERN = re.compile(r"[0-9A-Fa-f]{35}\Z")


class HIBPError(RuntimeError):
    """Raised when HIBP cannot provide a valid range response."""


def hash_password(password: str) -> str:
    """Return the uppercase SHA-1 digest HIBP uses for range searches."""
    # HIBP requires SHA-1 for corpus lookup. This is not password storage.
    # Source: https://haveibeenpwned.com/API/v3#SearchingPwnedPasswordsByRange
    return sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()


def split_sha1(password: str) -> tuple[str, str]:
    """Split a password digest into the 5-char prefix and 35-char suffix."""
    digest = hash_password(password)
    return digest[:5], digest[5:]


def parse_hash_range(response_body: str, target_suffix: str) -> int:
    """Return the prevalence count for target_suffix, or zero if absent."""
    if not HASH_SUFFIX_PATTERN.fullmatch(target_suffix):
        raise ValueError("target suffix must contain 35 hexadecimal characters")

    lines = response_body.splitlines()
    if not lines:
        raise HIBPError("HIBP returned an empty response")

    normalized_target = target_suffix.upper()
    for line in lines:
        suffix, separator, count_text = line.partition(":")
        if (
            separator != ":"
            or not HASH_SUFFIX_PATTERN.fullmatch(suffix)
            or not count_text.isascii()
            or not count_text.isdecimal()
            or len(count_text) > 20
        ):
            raise HIBPError("HIBP returned a malformed response")

        if suffix.upper() == normalized_target:
            return int(count_text)

    return 0


def fetch_hash_range(prefix: str) -> str:
    """Fetch all HIBP SHA-1 suffixes that share a five-character prefix."""
    if not HASH_PREFIX_PATTERN.fullmatch(prefix):
        raise ValueError("prefix must contain 5 hexadecimal characters")

    # Padding reduces response-size information leakage; a descriptive user agent
    # follows HIBP's API requirements.
    # Sources:
    # https://haveibeenpwned.com/API/v3#PwnedPasswordsPadding
    # https://haveibeenpwned.com/API/v3#UserAgent
    request = Request(
        HIBP_RANGE_URL + prefix.upper(),
        headers={
            "Add-Padding": "true",
            "User-Agent": USER_AGENT,
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise HIBPError("HIBP returned an unexpected HTTP status")
            response_bytes = response.read()
    except HIBPError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError) as error:
        raise HIBPError("HIBP request failed") from error

    if len(response_bytes) > MAX_RESPONSE_BYTES:
        raise HIBPError("HIBP response exceeded the allowed size")

    try:
        return response_bytes.decode("ascii")
    except UnicodeDecodeError as error:
        raise HIBPError("HIBP returned a non-ASCII response") from error


def check_password(
    password: str,
    *,
    fetcher: Callable[[str], str] = fetch_hash_range,
) -> int:
    """Return how many times password appears in the HIBP corpus."""
    prefix, suffix = split_sha1(password)
    response_body = fetcher(prefix)
    return parse_hash_range(response_body, suffix)


def run_cli(
    *,
    password_reader: Callable[[str], str] = getpass,
    output: Callable[[str], None] = print,
    password_checker: Callable[[str], int] = check_password,
) -> int:
    """Run the interactive command-line interface and return an exit code."""
    output("=== HIBP Pwned Password Checker (K-anonymity) ===")

    try:
        password = password_reader("กรอกรหัสผ่านที่ต้องการตรวจสอบ: ")
    except (EOFError, KeyboardInterrupt):
        output("\nยกเลิกการตรวจสอบ")
        return 130

    if password == "":
        output("ข้อผิดพลาด: รหัสผ่านต้องไม่เป็นค่าว่าง")
        return 2

    output("กำลังตรวจสอบกับ Have I Been Pwned...")
    try:
        count = password_checker(password)
    except HIBPError:
        output("ข้อผิดพลาด: ไม่สามารถตรวจสอบกับ HIBP ได้ กรุณาลองใหม่ภายหลัง")
        return 1

    output("\nผลการตรวจสอบ:")
    if count > 0:
        output("พบรหัสผ่านนี้ใน HIBP: ใช่")
        output(f"จำนวนครั้งที่พบ: {count:,} ครั้ง")
        output("คำแนะนำ: ไม่ควรใช้รหัสผ่านนี้ และควรเปลี่ยนทันทีหากกำลังใช้อยู่")
    else:
        output("ไม่พบรหัสผ่านนี้ใน HIBP")
        output("จำนวนครั้งที่พบ: 0 ครั้ง")

    output("แหล่งข้อมูล: Have I Been Pwned - Pwned Passwords")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI options and start the checker."""
    parser = argparse.ArgumentParser(description="ตรวจสอบรหัสผ่านกับ HIBP")
    parser.add_argument(
        "--show-password",
        action="store_true",
        help="แสดงรหัสผ่านขณะพิมพ์ (ใช้สำหรับ demo เท่านั้น)",
    )
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    password_reader = input if args.show_password else getpass
    return run_cli(password_reader=password_reader)


if __name__ == "__main__":
    raise SystemExit(main())
