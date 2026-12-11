"""Command-line interface for whatsapp-detect."""

import argparse
import json
import pathlib
import sys

from .detector import detect


def _local_fetcher(path):
    def fetch(url):
        candidate = pathlib.Path(url)
        if not candidate.is_absolute():
            candidate = pathlib.Path.cwd() / candidate
        if not candidate.is_file():
            return {"url": url, "status": None, "text": "", "error": "FileNotFoundError"}
        return {"url": url, "status": 200, "text": candidate.read_text(encoding="utf-8"), "error": None}

    return fetch


def main(argv=None):
    parser = argparse.ArgumentParser(description="Detect phone-bearing WhatsApp contact paths in HTML sites.")
    parser.add_argument("site", help="HTTP(S) URL or a local HTML file")
    parser.add_argument("--contact-url", help="optional contact page to inspect after the home page")
    args = parser.parse_args(argv)
    fetcher = None
    site = args.site
    if not site.startswith("http"):
        fetcher = _local_fetcher(site)
    result = detect(site, contact_url=args.contact_url, fetcher=fetcher)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] in {"yes", "no"} else 2


if __name__ == "__main__":
    sys.exit(main())
