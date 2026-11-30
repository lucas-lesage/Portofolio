"""Command line entry point: python build.py [--out _site] [--base-url /]."""
import argparse
import sys
from pathlib import Path

from portfolio.build import SitePaths, build_site
from portfolio.errors import ContentError


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the static portfolio site.")
    parser.add_argument("--out", default="_site", help="output directory (default: _site)")
    parser.add_argument("--base-url", default=None, help="override base_url from site.yaml")
    args = parser.parse_args()
    try:
        result = build_site(SitePaths.from_root(Path(__file__).resolve().parent),
                            Path(args.out), args.base_url)
    except ContentError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"built {len(result.routes)} pages into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
