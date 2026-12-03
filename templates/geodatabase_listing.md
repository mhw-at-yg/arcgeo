# Enterprise Geodatabase Listing Template

When you need `arcgeo` to authenticate you against your configured ArcGIS portal and then hand you a connection to an enterprise geodatabase (example: `sqlapps-dev`), this template shows the common pattern. It adds CLI flags for the target server/database and reuses the shared login helpers so everyone gets the same profile/session semantics.

Configure `ARCGEO_PORTAL` in `.env` or pass `--portal` before running.

## Example CLI goal

```
uv run arcgeo --profile env-admin --server https://sqlapps-dev/sqlserver --gdb YG_Enterprise_GDB --version dbo.DEFAULT
```

This will:

1. Sign you into the portal via the `arcgeo` login flow (`build_parser()`/`connect()`).
2. Locate the enterprise geodatabase by server name & database name.
3. List the registered feature classes (tables) that you may then expose in Streamlit or other tools.

## Template snippet

```python
from __future__ import annotations

from arcgeo.main import build_parser, connect
from arcgis.gis import GIS
from typing import Iterable


def list_feature_classes_from_gdb(
    gis: GIS, server: str, gdb_name: str, version: str = "dbo.DEFAULT"
) -> None:
    """Find the Enterprise Geodatabase and list its feature classes/tables."""

    # The Admin API exposes a list of registered geodatabases.
    databases = gis.admin.databases.list()
    target = next(
        (
            db
            for db in databases
            if db.get("server") and server in db["server"] and db.get("databaseName") == gdb_name
        ),
        None,
    )

    if not target:
        raise RuntimeError(f"Unable to find geodatabase {gdb_name} on {server}")

    geodb = gis.admin.databases.get(target["id"])
    if not geodb:
        raise RuntimeError("Could not load the selected geodatabase via the Admin API.")

    print(f"Listing feature classes in {gdb_name} (version {version}):")
    for table in getattr(geodb, "tables", []):
        print(f"- {table.get('name')}: {table.get('description', 'no description')}")


def run_geodb_listing(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    parser.add_argument("--server", required=True, help="The database server (e.g. https://sqlapps-dev/sqlserver)")
    parser.add_argument("--gdb", required=True, help="Enterprise geodatabase name (Registered database name)")
    parser.add_argument("--version", default="dbo.DEFAULT", help="Version to inspect (default: dbo.DEFAULT)")

    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.portal_url or not args.portal_url.strip():
        parser.print_help()
        return 2

    gis = connect(
        portal_url=args.portal_url,
        username=args.username,
        password=args.password,
        api_key=args.api_key,
        profile=args.profile,
        use_os_auth=args.os_auth,
    )

    list_feature_classes_from_gdb(gis, args.server, args.gdb, args.version)
    return 0
```

### Hooking it up

- Register `run_geodb_listing()` as a second CLI entry point (for example, `uv run arcgeo-gdb ...`) or add a `gdb` subcommand inside `main.py`.
- The template assumes `gis.admin.databases.list()` returns dictionaries with `server`, `databaseName`, and `id` keys. Adjust the attribute names if your deployment formats them differently.
- Once `arcgeo` creates the `GIS`, downstream code can use `geodb.tables`/`geodb.feature_classes` to keep driving your visualization pipeline without extra login logic.
