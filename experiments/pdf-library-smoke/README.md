# Synthetic PDF library smoke

An independently authored example using public PDF libraries and a generated
one-page form. No uploaded files, service connections, signing providers,
credentials, product source, environment inspection or deployment. Browser
traffic for the trial is confined to the loopback fixture server.

Run `npm install --ignore-scripts` followed by `node smoke.mjs format`.
With Playwright browsers already installed, run `node smoke.mjs chromium`,
`node smoke.mjs firefox` or `node smoke.mjs webkit`.
The GitHub Actions branch workflow exercises the same fixed fixture. Tests check
text, nonblank rendering, native field editing and preservation of the original.
These are library smoke tests, not application release, PDF conformance,
security, trust, accessibility or fidelity certification. Direct dependencies
are version-pinned; transitive dependencies are not locked in this first run.
