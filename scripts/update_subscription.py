#!/usr/bin/env python3
"""Fetch public proxy share links and publish a Base64 subscription safely."""
from __future__ import annotations

import base64
import html
import re
import sys
import urllib.request
from pathlib import Path

SOURCE_URL = "https://alvin9999.com/v2ray%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7/"
OUTPUT = Path("subscribe.txt")
SCHEMES = ("vmess", "vless", "trojan", "ss", "ssr", "hysteria2", "hy2", "tuic", "anytls")
LINK_RE = re.compile(
    r"(?i)(?:" + "|".join(re.escape(s) for s in SCHEMES) + r")://[^\s\"'<>]+"
)
TRAILING = "）)]}，。；、,.;"


def main() -> int:
    request = urllib.request.Request(
        SOURCE_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; v2sub-updater/1.0)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            if response.status != 200:
                raise RuntimeError(f"source returned HTTP {response.status}")
            raw = response.read()
        page = html.unescape(raw.decode("utf-8", errors="replace"))
    except Exception as exc:
        print(f"ERROR: cannot fetch source: {exc}", file=sys.stderr)
        return 1

    found: list[str] = []
    seen: set[str] = set()
    for match in LINK_RE.finditer(page):
        link = match.group(0).rstrip(TRAILING)
        # Reject obvious masked/placeholder values and malformed empty links.
        if "@" in link and ("***" in link or "xxxxx" in link.lower()):
            continue
        if link not in seen and len(link) > len(link.split("://", 1)[0]) + 3:
            seen.add(link)
            found.append(link)

    if not found:
        print("ERROR: no usable share links found; keeping previous subscription.", file=sys.stderr)
        return 2

    payload = base64.b64encode("\n".join(found).encode("utf-8")) + b"\n"
    temp = OUTPUT.with_suffix(".txt.tmp")
    temp.write_bytes(payload)
    temp.replace(OUTPUT)
    print(f"Published {len(found)} unique share links ({len(payload)} Base64 bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
