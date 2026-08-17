"""
Single source of truth for the application version.

Used by the API (`/health`, OpenAPI) and to bust the browser cache on static
assets: the stylesheet is served as `style.css?v=<version>`, so a released
change is never hidden behind a stale copy in someone's browser.

Bump it together with the CHANGELOG entry.
"""

APP_VERSION = "1.13.0"
