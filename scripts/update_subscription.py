#!/usr/bin/env python3
"""Fetch public proxy share links from both Free Air pages and publish Base64 safely."""
from __future__ import annotations

import base64
import html
import re
import sys
import urllib.request
from pathlib import Path

SOURCE_URLS = (
    "https://alvin9999.com/v2ray%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7/",
    "https://alvin9999.com/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7/",
)
OUTPUT = Path("subscribe.txt")
SCHEMES = (
    "vmess", "vless", "trojan", "ss", "ssr", "hysteria", "hysteria2",
    "hy2", "tuic", "anytls", "socks", "socks5", "http", "https",
    "wireguard", "wg", "snell", "mieru", "juicity",
)
LINK_RE = re.compile(
    r"(?i)(?<![a-z0-9+.-])(?:" + "|".join(re.escape(s) for s in SCHEMES)
    + r")://[^\s\"'<>\u3000]+"
)
CF_EMAIL_RE = re.compile(
    r'<a\b[^>]*data-cfemail=["\']([0-9a-fA-F]+)["\'][^>]*>.*?</a>',
    re.IGNORECASE | re.DOTALL,
)
TAG_RE = re.compile(r"<[^>]*>")
TRAILING = "）)]}，。；、,.;" + chr(96)


def decode_cf_email(encoded: str) -> str:
    """Decode Cloudflare's data-cfemail value."""
    try:
        data = bytes.fromhex(encoded)
        key = data[0]
        return "".join(chr(byte ^ key) for byte in data[1:])
    except (ValueError, IndexError):
        return ""


def extract_page_text(raw: bytes) -> str:
    page = raw.decode("utf-8", errors="replace")
    # Cloudflare may split a share URI around a protected e-mail anchor.
    page = CF_EMAIL_RE.sub(lambda m: decode_cf_email(m.group(1)), page)
    page = html.unescape(page)
    # Remove markup after decoding protected anchor contents.
    page = TAG_RE.sub("", page)
    return html.unescape(page)


def fetch(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; v2sub-updater/2.0)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        if response.status != 200:
            raise RuntimeError(f"{url} returned HTTP {response.status}")
        return extract_page_text(response.read())


def main() -> int:
    all_links: list[str] = []
    seen: set[str] = set()
    counts: dict[str, int] = {}

    # Require both sources to load successfully; never publish a partial fetch.
    try:
        pages = [(url, fetch(url)) for url in SOURCE_URLS]
    except Exception as exc:
        print(f"ERROR: cannot fetch all sources: {exc}; keeping previous subscription.",
              file=sys.stderr)
        return 1

    for source_url, page in pages:
        source_count = 0
        for match in LINK_RE.finditer(page):
            link = match.group(0).rstrip(TRAILING)
            scheme = link.split("://", 1)[0].lower()
            if any(marker in link.lower() for marker in ("[email", "***", "xxxxx")):
                continue
            if len(link) <= len(scheme) + 3:
                continue
            if link not in seen:
                seen.add(link)
                all_links.append(link)
                counts[scheme] = counts.get(scheme, 0) + 1
                source_count += 1
        print(f"{source_url}: found {source_count} new links")

    if not all_links:
        print("ERROR: no usable share links found; keeping previous subscription.",
              file=sys.stderr)
        return 2

    payload = base64.b64encode("\n".join(all_links).encode("utf-8")) + b"\n"
    temp = OUTPUT.with_suffix(".txt.tmp")
    temp.write_bytes(payload)
    temp.replace(OUTPUT)

    summary = ", ".join(f"{kind}={count}" for kind, count in sorted(counts.items()))
    print(f"Published {len(all_links)} unique share links ({len(payload)} Base64 bytes).")
    print(f"Protocol counts: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
