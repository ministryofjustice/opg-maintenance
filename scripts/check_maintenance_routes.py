#!/usr/bin/env python3
"""Request each registered maintenance route"""

import argparse
import codecs
import math
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import html5lib


SERVER_FILE = (
    Path(__file__).resolve().parent.parent / "service-maintenance/internal/server/server.go"
)
HANDLE_CALL = re.compile(r"^[ \t]*router\.Handle\s*\(\s*([^,\n]+)\s*,", re.MULTILINE)
LITERAL_PATH = re.compile(r'"(/[^"\\]*)"')
PREFIX = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?")


def nonnegative_seconds(value: str) -> float:
    try:
        seconds = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("pause must be a non-negative number of seconds")
    if not math.isfinite(seconds) or seconds < 0:
        raise argparse.ArgumentTypeError("pause must be a non-negative number of seconds")
    return seconds


def print_html(html: bytes, url: str, encoding: str | None) -> None:
    encoding = encoding or "utf-8"
    try:
        codecs.lookup(encoding)
    except LookupError:
        encoding = "utf-8"
    print()
    print(f"++++++++++++++++++++ {url} ++++++++++++++++++++")
    print(html.decode(encoding, errors="replace"))
    print()


def check_html(html: bytes, url: str, encoding: str | None) -> bool:
    parser = html5lib.HTMLParser()
    parser.parse(html, transport_encoding=encoding)
    for (line, column), code, details in parser.errors:
        print(
            f"HTML ERROR {url}:{line}:{column}: {code} {details}",
            file=sys.stderr,
        )
    return not parser.errors


def routes() -> list[str]:
    source = SERVER_FILE.read_text(encoding="utf-8")
    paths = []
    for argument in HANDLE_CALL.findall(source):
        match = LITERAL_PATH.fullmatch(argument.strip())
        if not match:
            raise ValueError(f"Unsupported router.Handle path: {argument.strip()}")
        paths.append(match.group(1))
    if not paths:
        raise ValueError(f"No router.Handle paths found in {SERVER_FILE}")
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", nargs="?", help="Optional hostname prefix, e.g. 204")
    parser.add_argument("--verbose", action="store_true", help="Show the HTML for each page")
    parser.add_argument(
        "--pause", type=nonnegative_seconds, default=3.0,
        help="Seconds to wait between requests (default: 3; 0 disables the pause)",
    )
    args = parser.parse_args(argv)
    if args.prefix is not None and not PREFIX.fullmatch(args.prefix):
        parser.error("prefix must be a valid DNS label")

    try:
        paths = routes()
    except (OSError, ValueError) as error:
        print(f"Could not read routes: {error}", file=sys.stderr)
        return 1

    host = "maintenance.opg.service.justice.gov.uk"
    if args.prefix:
        host = f"{args.prefix}.{host}"

    failed = False
    for index, path in enumerate(paths):
        if index and args.pause:
            time.sleep(args.pause)
        url = f"https://{host}{path}"
        try:
            try:
                response = urlopen(url, timeout=10)
            except HTTPError as error:
                response = error
            with response:
                status = response.status
                html = response.read()
                encoding = response.headers.get_content_charset()
                if args.verbose:
                    print_html(html, url, encoding)
                valid_html = check_html(html, url, encoding)
            print(f"{status} {url}")
            if not 200 <= status < 300 or not valid_html:
                failed = True
        except (URLError, OSError) as error:
            print(f"ERROR {url}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
