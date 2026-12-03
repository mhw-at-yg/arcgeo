# Known issues

This project is an experimental prototype. These correctness issues remain open.

## Public-layer searches can use an authenticated session

In `src/arcgeo/main.py`, the `--list-public` guard excludes explicit usernames
and API keys but does not exclude `--profile` or `--os-auth`. Searches using
those options can return content available to the signed-in user, not just
public content.

Workaround: use `--list-public` without any authentication options and verify
that the connection reports `anonymous`. Do not assume output from an
authenticated session is safe to publish.

## Streamlit template does not hand off the GIS session

In `templates/streamlit_app.md`, `launch_streamlit_app()` accepts a `GIS` object
but does not use it or pass it to the Streamlit app. The documented shared-session
handoff is therefore incomplete. The snippet is not a working authenticated
Streamlit integration; implement and test session handling inside the app before
using it.

## Geodatabase template is unverified and does not select a version

The API assumptions in `templates/geodatabase_listing.md`, including
`gis.admin.databases` and the returned object shapes, have not been verified
against a live deployment. The example command also requires wiring up the
additional CLI entry point or subcommand described in the template.

The `--version` argument only changes the printed label; it does not select a
geodatabase version. Do not rely on the output to establish which version was
queried. Verify the APIs and implement actual version selection before use.
