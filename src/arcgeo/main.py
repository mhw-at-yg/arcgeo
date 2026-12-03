from __future__ import annotations

import argparse
import getpass
import os
import sys
from typing import Iterable

from arcgis.gis import GIS
from dotenv import dotenv_values


class PortalArgumentParser(argparse.ArgumentParser):
    def parse_args(self, args=None, namespace=None):
        parsed = super().parse_args(args, namespace)
        if parsed.portal_url is None:
            parsed.portal_url = os.environ.get("ARCGEO_PORTAL")
            if parsed.portal_url is None:
                try:
                    with open(".env", encoding="utf-8") as stream:
                        parsed.portal_url = dotenv_values(stream=stream).get("ARCGEO_PORTAL")
                except FileNotFoundError:
                    pass
                except (OSError, UnicodeError):
                    self.error("Cannot read .env; ensure it is readable UTF-8 or use --portal.")
        return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = PortalArgumentParser(
        prog="arcgeo",
        description="Minimal CLI (arcgeo) to connect to an ArcGIS portal.",
    )
    parser.add_argument(
        "--portal",
        "--portal-url",
        dest="portal_url",
        help="Portal URL (default: ARCGEO_PORTAL in the environment or current directory's .env).",
    )
    parser.add_argument(
        "--username",
        help="Portal username (prompted if provided without --password).",
    )
    parser.add_argument(
        "--password",
        help="Portal password. If omitted and --username is supplied you will be prompted.",
    )
    parser.add_argument(
        "--os-auth",
        action="store_true",
        help="Use the operating system credentials for Windows Integrated Authentication.",
    )
    parser.add_argument(
        "--profile",
        help=(
            "Name of an ArcGIS profile to load or save. Combine with --username/--password once to create "
            "it; afterwards you can use --profile alone."
        ),
    )
    parser.add_argument(
        "--api-key",
        help="API key to use instead of username/password when supported.",
    )
    parser.add_argument(
        "--list-public",
        action="store_true",
        help="After connecting anonymously, list sample public Feature Layers.",
    )
    parser.add_argument(
        "--public-owner-prefix",
        default="",
        help="Prefix for the owner search when --list-public is used (default: empty).",
    )
    return parser


def connect(
    portal_url: str,
    username: str | None = None,
    password: str | None = None,
    api_key: str | None = None,
    profile: str | None = None,
    use_os_auth: bool = False,
) -> GIS:
    if use_os_auth:
        try:
            import requests_negotiate_sspi  # type: ignore # noqa: F401 - ensure dependency available
        except ImportError as exc:  # pragma: no cover - defensive guard for missing dep
            raise RuntimeError(
                "--os-auth requires the requests-negotiate-sspi package. "
                "Run `uv sync` to install updated dependencies."
            ) from exc
        return GIS(portal_url, auth_mode="windows")

    if api_key:
        return GIS(portal_url, api_key=api_key)

    if username:
        if password is None:
            password = getpass.getpass("ArcGIS password: ")
        return GIS(portal_url, username=username, password=password, profile=profile)

    if profile:
        return GIS(portal_url, profile=profile)

    return GIS(portal_url, anonymous=True)


def resolve_active_username(gis: GIS) -> str:
    try:
        me = gis.users.me
    except Exception:
        return "unknown"
    return me.username if me else "anonymous"


def search_public_layers(gis: GIS, owner_prefix: str) -> None:
    query = f"owner:{owner_prefix}*"
    print(f"Searching public Feature Layers by '{query}' ...")
    try:
        results = gis.content.search(query, item_type="Feature Layer", max_items=10)
    except Exception as ex:
        print(f"Failed to search public content: {ex}", file=sys.stderr)
        return

    if not results:
        print("No public Feature Layers found for that query.")
        return

    for item in results:
        print(f"- {item.title} ({item.type}) :: {item.homepage}")


def run(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.portal_url or not args.portal_url.strip():
        parser.print_help()
        print("Set --portal or ARCGEO_PORTAL in .env or the environment.", file=sys.stderr)
        return 2

    if args.os_auth and (args.username or args.password or args.api_key or args.profile):
        parser.error("--os-auth cannot be combined with username/password, --profile, or --api-key.")
    if args.profile and args.api_key:
        parser.error("--profile cannot be combined with --api-key.")

    try:
        gis = connect(
            portal_url=args.portal_url,
            username=args.username,
            password=args.password,
            api_key=args.api_key,
            profile=args.profile,
            use_os_auth=args.os_auth,
        )
    except Exception as ex:  # pragma: no cover - CLI feedback path
        print(f"Failed to connect to {args.portal_url}: {ex}", file=sys.stderr)
        return 1

    portal_name = getattr(getattr(gis, "properties", None), "portalName", "Unknown portal")
    username = resolve_active_username(gis)

    if args.os_auth and username == "anonymous":
        print(
            "Failed to sign in with Windows Integrated Authentication; the portal treated this connection as anonymous.",
            file=sys.stderr,
        )
        print(
            "Ensure you are logged on with a domain account that has portal access and that your environment has requests-negotiate-sspi installed.",
            file=sys.stderr,
        )
        return 1

    print(f"Connected to {portal_name} at {args.portal_url} as {username}")

    if args.list_public and not args.username and not args.api_key:
        search_public_layers(gis, args.public_owner_prefix)
    elif args.list_public:
        print("--list-public is intended for anonymous connections; skipping search.")
    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
