# HA Matter Lite

A Home Assistant app repository with an unofficial, low-memory Matter server for small machines such as a
Raspberry Pi 3. It packages the prebuilt image of
[mrfyda/rs-matter-server](https://github.com/mrfyda/rs-matter-server); all credit for the server goes there.

**Experimental.** If your machine has 2 GB of RAM or more, use the official Matter Server.

## Install

1. In Home Assistant: **Settings → Apps → Install app → ⋮ → Repositories**, and add this repository's URL.
2. Follow [rs_matter_server/DOCS.md](rs_matter_server/DOCS.md). There is one permission step before the first start.

Do not rename or move this repository once devices are paired: the app id, and so its storage folder, comes from the URL.
To see the app id for a URL: `python3 scripts/check.py --app-id https://github.com/<owner>/ha-matter-lite`

## Maintain

See [AGENTS.md](AGENTS.md).
