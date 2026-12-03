# arcgeo

This repo shows how `arcgeo`, a lightweight CLI built on `uv`, wires up the ArcGIS API for Python against an ArcGIS portal. Examples use the Yukon Government enterprise portal.

Experimental prototype: see [Known issues](KNOWN_ISSUES.md) for correctness limitations, including incomplete extension templates. Local checks have been run on Windows; other platforms have not been verified. Windows Integrated Authentication remains nonworking as noted below.

This should work on a machine that does not have python or arcgis pre-installed.

## Getting started

Pre-req: install `uv` if you haven't already.

```powershell
# ensure uv is up to date
uv self update

# Install dependencies into the uv-managed virtual environment
uv sync
```

Choose a portal with `--portal`, or create a `.env` file in the directory where you run the CLI:

```dotenv
ARCGEO_PORTAL=https://maps.gov.yk.ca/portal
```

`--portal` overrides the default. An existing `ARCGEO_PORTAL` environment variable takes precedence over `.env`. With no portal configured, the CLI shows help and exits without connecting. `--portal-url` remains an alias for `--portal`.

**Credential safety:** prefer the interactive password prompt instead of `--password`. Passwords and API keys supplied as command arguments can be exposed in shell history, process listings, or logs. Use only a trusted HTTPS portal when authenticating; the CLI does not enforce HTTPS. Do not commit credentials or share logs containing them.

Run the CLI (the examples below assume the `.env` above):

```powershell
uv run arcgeo --help
uv run arcgeo --portal https://maps.gov.yk.ca/portal --list-public
uv run arcgeo --username <your.portal.user>
# You will be prompted for a password unless you pass --password
uv run arcgeo --os-auth                 # NOT WORKING - rely on your Windows login (IWA)
uv run arcgeo --username <user> --profile yg-portal  # create/update a saved profile
uv run arcgeo --profile yg-portal       # reuse the saved credentials
uv run arcgeo --list-public        # lists public Feature Layers
```

The first run will be really slow, a dozen or more seconds before anything happens while Python is busy compiling byte code. Subsequent runs will be much faster.


## Install as a tool

Installing as a tool will mean that you can run `arcgeo` from anywhere on your system, without having to navigate to the directory where the script is located or preface with `uv run`.

```powershell
cd path/to/arcgeo
uv tool install .

# editable mode, changes in py code will be reflected immediately
uv tool install --editable .
```

```
arcgeo --help
```


## Exploring anonymous access

Running `uv run arcgeo` with a portal configured but without credentials connects anonymously and lets you see whatever the portal exposes publicly. Append `--list-public` to see a short listing of public Feature Layers.

```powershell
❯ uv run arcgeo --list-public
Connected to ArcGIS Enterprise at https://maps.gov.yk.ca/portal as anonymous
Searching public Feature Layers by 'owner:*' ...
- WFM_symbology_test1 (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=7333b1227ca64d618db3430e3c496bb6
- Coal leases - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=51e4061841594b849dd7d0c8c1cf5ae1
- Placer leases - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=515902970e224a04879fc6b63c81bb50
- NTS Index - 10k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=4021412425ca4423b7cd8c7ed80eacac
- NTS Index - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=9d33654937d7402594a44d3fc8bfd39d
- Quartz land use permits - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=49d995b94ebb401cb3f0598260d9571a
- Mining districts - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=6864a8de5d53445eb21e75fb3cce6e86
- Coal exploration licenses - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=04ef61941b3146c1a157dd175ea79675
- Placer land use permits - 50k (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=c209f25ad09a46d48b39d2457b31b86d
- CSW_LAND_TENURE_LAND_DISPOSITION_POLY_SVW_NEW (Feature Service) :: https://maps.gov.yk.ca/portal/home/item.html?id=32c95d0ab6864d99889d82545130c4ca
```

In code:

```python
from arcgis.gis import GIS
gis = GIS("https://maps.gov.yk.ca/portal", anonymous=True)
public_layers = gis.content.search("owner:yukon*", item_type="Feature Layer")
```


### Saving credentials with profiles

ArcGIS profiles let you cache the session/token that the ArcGIS API for Python generates so you do not have to re-enter your username/password each time. Run the CLI once with `--username`, optional `--password`, and `--profile <name>` to create a profile. The underlying `GIS` object stores the non-sensitive info in `~/.arcgisprofile` and the password in your OS keyring. After the profile exists, run `uv run arcgeo --profile <name>` with the same portal configured (via `.env` or `--portal`) to reuse it. Profiles cannot be combined with `--api-key` or `--os-auth`.

Login with user and pass, and save credentials to a profile for later use:

```powershell
❯ uv run arcgeo --username DEPT-Administator --profile env-admin
ArcGIS password: {enter password}
Connected to ArcGIS Enterprise at https://maps.gov.yk.ca/portal as DEPT-Administator
```

```powershell
❯ uv run arcgeo --profile env-admin
Connected to ArcGIS Enterprise at https://maps.gov.yk.ca/portal as DEPT-Administator
```

### Using Windows Integrated Authentication
_NOT WORKING_

If your workstation already has access to the portal via Windows Integrated Authentication, add `--os-auth`. The CLI will call `arcgis.gis.GIS` with `auth_mode="windows"` so you are signed in as the currently logged in domain user without having to specify a username or password.

This flow depends on the `requests-negotiate-sspi` package (installed automatically via `uv sync`). If you pull these changes into an existing checkout, re-run `uv sync` to get the dependency; without it the portal will treat you as anonymous and the CLI will exit with an error explaining that OS auth failed.


## Extending arcgeo for your own app

`arcgeo` is just the login/CLI layer – your teams can keep their working Streamlit (or other) app inside `src/` and let `arcgeo` authenticate the GIS session for them. Copy or adapt the template in `templates/streamlit_app.md` whenever you need to run a custom entry point after login. It shows how to reuse `build_parser()`/`connect()` from `src/arcgeo/main.py`, tunnel `streamlit run` through a shared `GIS`, and forward any extra Streamlit arguments.

Need to reach into an enterprise geodatabase (for instance `sqlapps-dev`) once you’re logged in? `templates/geodatabase_listing.md` covers a sample CLI wrapper that accepts `--server`/`--gdb`/`--version`, finds the matching registered geodatabase via `gis.admin.databases`, and lists available feature classes so you can plug them into downstream tools.

Add a script/command that calls `run_streamlit_command()` (or a similar wrapper) so your app can be launched via `uv run arcgeo-streamlit --username ...`. From there, your Streamlit `main(gis: GIS, …)` keeps using the same GIS object that `arcgeo` created, so you don't duplicate the auth logic.


## Future work

- Add first-class OAuth2 support (same flow ArcGIS Pro uses) so users can sign in via their enterprise identity provider without storing passwords locally. This would involve registering a client ID in the portal, launching `/sharing/oauth2/authorize`, handling the returned authorization code, and persisting the refresh token/profile for reuse.

## License

MIT License. Copyright (c) 2025-2026 Matt Wilkie and Yukon government. See [LICENSE](LICENSE).
