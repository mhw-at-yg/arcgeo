# Streamlit Extension Template

Use this template as a starting point when you want `arcgeo` to authenticate you against your configured ArcGIS portal and then hand the session off to a Streamlit app that lives in your `src/` tree (for example, `src/main.py`). The template shows the pieces you need, plus a sample runner that you can copy into `src/arcgeo` or your own package.

Configure `ARCGEO_PORTAL` in `.env` or pass `--portal` before running.

## Goals

1. Reuse `arcgeo`'s CLI parser and `connect()` helper so everyone gets the same login flow.
2. Pass the authenticated `arcgis.gis.GIS` object to your existing Streamlit entry point instead of re-doing the login logic.
3. Keep the Streamlit entry point focused on UI/data – authorization can stay in `arcgeo`.

## Minimal layout

```
arcgeo/
├── src/
│   ├── arcgeo/             # shared CLI/login layer
│   └── your_streamlit_app/ # copy your existing main.py in here
│       └── main.py         # expose a callable `main(gis, **kwargs)`
└── templates/
    └── streamlit_app.md    # this file
```

## Template code

Copy the snippet below and adapt it for your app. It ships inside `arcgeo` (for example, under `src/arcgeo/commands/streamlit.py`) and gets invoked by a new CLI entry point or subcommand. The key part is that the `GIS` object returned by `connect()` is passed straight to your Streamlit app before you call `streamlit run`.

```python
from __future__ import annotations

import argparse
from typing import Iterable

from arcgeo.main import build_parser, connect
from arcgis.gis import GIS

STREAMLIT_SCRIPT = "src/your_streamlit_app/main.py"  # update to point at your existing Streamlit app


def launch_streamlit_app(gis: GIS, streamlit_args: list[str] | None = None) -> int:
    """Call the Streamlit CLI once we have a logged-in GIS instance."""
    import streamlit.web.cli as st_cli

    command = ["streamlit", "run", STREAMLIT_SCRIPT]
    if streamlit_args:
        command.extend(streamlit_args)
    st_cli.main(command)
    return 0


def run_streamlit_command(argv: Iterable[str] | None = None) -> int:
    """Example CLI entry point that reuses arcgeo's parser and login helpers."""
    parser = build_parser()
    parser.add_argument(
        "--streamlit-args",
        nargs=argparse.REMAINDER,
        help="Arguments forwarded directly to `streamlit run`.",
    )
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

    return launch_streamlit_app(gis, args.streamlit_args)
```

### Key touchpoints

- `launch_streamlit_app` is the reusable hook that runs `streamlit run` and can be customized with extra environment variables, app arguments, or logging.
- `run_streamlit_command` reuses `build_parser()` so all of the existing CLI switches still apply. Add it as a new CLI entry point (for example, register a `uv run arcgeo-streamlit` script or a subcommand inside `src/arcgeo/main.py`).
- The Streamlit side (e.g., `src/main.py`) should expose `def main(gis: GIS, **kw): ...` and import `arcgeo` if it needs to read portal metadata from `gis`.

Once this template is wired into `uv` (via package entry points or `uv run arcgeo`), your Streamlit team can simply run `uv run arcgeo-streamlit --username ... --streamlit-args --server.port 8501`, and they get the shared login flow before launching their visualizations.
