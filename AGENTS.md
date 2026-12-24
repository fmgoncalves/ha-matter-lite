# Maintaining HA Matter Lite

This repository packages [mrfyda/rs-matter-server](https://github.com/mrfyda/rs-matter-server), an unofficial Matter
server in Rust, as a Home Assistant app. It exists for one reason: the official Matter Server makes 1 GB machines such as
a Raspberry Pi 3 stop responding. Every change must keep the app usable on that hardware.

Your job is packaging: follow upstream releases, follow Home Assistant's app and Matter API changes, and keep the footprint
small. Server bugs are fixed upstream, not here.

## Layout

| Path | Purpose |
| --- | --- |
| `repository.yaml` | Marks this as a Home Assistant app repository |
| `rs_matter_server/config.yaml` | The app. Its `version` is also the image tag that gets pulled |
| `rs_matter_server/upstream.json` | Pinned upstream version and image index digest |
| `rs_matter_server/DOCS.md`, `CHANGELOG.md` | Shown to users in Home Assistant |
| `scripts/check.py` | Invariants, image digest, architectures, download size |
| `scripts/smoke.sh`, `smoke_client.py` | Runs the image and connects with Home Assistant's client. Needs Docker |
| `.github/workflows/check.yml` | Runs both on every push |

## Do not break these

| Rule | Why |
| --- | --- |
| Never change `slug`, or the repository's URL once it is in use | Together they form the app id and the storage folder. A change means empty storage and pairing every device again |
| Keep `STORAGE_PATH: /config` on a writable `app_config` map | It holds the Matter fabric keys. The image runs as uid 65532, and this folder is one the user can `chown` over SSH |
| Keep `LISTEN_ADDRESS` on `127.0.0.1` | The API has no login. Home Assistant Core uses the host network, so loopback is enough |
| Keep `host_network: true` | Matter needs IPv6 link-local addresses and mDNS multicast |
| Keep `boot: manual` | If the app overloads a small machine, a power cycle must bring it back without the app |
| Pin exact versions, never `latest` or `0.1` | Upstream is pre-1.0 and can release several times a day |
| Use upstream's prebuilt image, never a `Dockerfile` built on the host | Compiling needs 4 GB of RAM or more. If a custom image becomes necessary, build it in GitHub Actions |
| Never commit keys, tokens, Thread datasets, Wi-Fi passwords or anything from a storage folder | The repository is public |

`scripts/check.py` enforces the ones it can. If a rule has to change, change the check and this table in the same commit
and explain why.

## Resource budget

- Memory: 50 MB at idle at most (`MAX_MB` in `smoke.sh`). Upstream claims about 11 MB, measured on a Mac.
- Download: 40 MB per architecture at most (`MAX_DOWNLOAD_MB` in `check.py`). It was 15 MB at 0.1.16.
- Do not add sidecars, shells, web pages, polling scripts or a base image with s6 to this app.
- Prefer upstream's defaults. Lowering `POLL_INTERVAL_SECS` adds CPU load and radio traffic for every device.
- Raising a limit needs a measured reason in the commit message.

## Updating to a new upstream release

1. Run `python3 scripts/check.py --latest`. It prints the comparison link.
2. Unless it fixes a security or data-loss bug, prefer a release that has been out for a week with no regressions reported.
3. Read every release note and the diff between the two versions. Look for changes to:
   - `Dockerfile`: user id, entrypoint, volumes, health check, base image
   - `server/src/main.rs`: options and environment variables that were renamed, removed or given new defaults
   - storage: file names, formats and migrations. Note whether going back to the old version would still work
   - `SCHEMA_VERSION` and `MIN_SUPPORTED_SCHEMA_VERSION` in `server/src/protocol/model.rs`
   - `PARITY.md`, "Known gaps": update the section below and `DOCS.md`
4. Get the new digest from the release notes, and update the version and digest in `upstream.json`, `version` in
   `config.yaml` and `CHANGELOG.md` together. In the changelog, tell users about anything they must do, such as a one-way
   storage change. If the digest in the notes differs from the registry's, stop and tell the maintainer.
5. Run `python3 scripts/check.py`, then `scripts/smoke.sh` where Docker is available, or let GitHub Actions run it.
6. Do not call a release good on a Raspberry Pi until someone has run it on one. Say what was and was not tested.

A packaging fix without a new upstream release is a problem, because `version` must equal an upstream tag: Home Assistant
will not offer it as an update. Hold it for the next upstream release, or tell the maintainer that users need to reinstall.
Reinstalling keeps the storage folder unless the user chooses to delete the app's data.

## Following Home Assistant

- **Matter client:** `python3 scripts/check.py --ha-client` prints the client that stable Home Assistant uses. Its
  `SCHEMA_VERSION` (`matter_server/common/const.py`) must lie between the server's minimum and current schema. It was 11
  against 11–13 at 0.1.16. `smoke.sh` fails if the two are incompatible.
- **App format:** the authority is `supervisor/apps/validate.py` in
  [home-assistant/supervisor](https://github.com/home-assistant/supervisor), at the current release tag. Look for deprecation
  warnings there, and in the [developer documentation](https://developers.home-assistant.io/docs/apps). `app_config`
  replaced `addon_config` in 2026.
- **Official server:** when Home Assistant raises its requirements, compare with the
  [official app](https://github.com/home-assistant/app-matter-server). If it ever runs well on 1 GB, say so: this repository
  should then be retired. Upstream does not document moving devices back to it.

If Home Assistant needs a newer protocol than upstream offers, do not work around it here. Keep the last working version,
warn users in `DOCS.md` not to update Home Assistant, and report it upstream.

## Known gaps, as of 0.1.16 (2026-12-24)

Check these against upstream before relying on them.

- Bluetooth pairing never connects, and scans constantly, so it is disabled. New Thread devices are paired with the
  Home Assistant phone app, which uses the phone's Bluetooth. This path has not been confirmed with this server.
- Upstream's documented hardware tests used a Wi-Fi plug. Users report Thread devices working (upstream issues 4 and 5).
- Firmware updates of devices, button events and Thread diagnostics are implemented but unproven on hardware.
- A restored backup belongs to root, so the user must run `chown -R` again.
- This app had not yet been run on a real Raspberry Pi when this file was written. Replace this line with measured memory
  and CPU figures once it has.

## Testing on a real small machine

Installs, updates and heavy log searches can freeze a 1 GB machine. Only test on one with its owner's agreement and someone
there to power cycle it, and follow this order:

1. Take a backup and copy it off the machine.
2. Install or update over SSH with Core stopped (`DOCS.md` has the commands). Start Core again even if it fails.
3. Wait until the machine is idle and note its memory use, then start the app.
4. Watch page response time and memory for at least five minutes, from another machine. Stop the app at the first response
   slower than 3 seconds; waiting longer can mean the stop command no longer gets through.
5. Test a restart of the app and check that paired devices come back.

## Ask the maintainer first

- Changing anything in "Do not break these", or adding another app
- Switching to a fork or another server. Check that it can keep the existing fabric, or devices must be paired again
- Pushing, tagging, or opening issues and pull requests upstream, unless they already asked for it

If upstream has been silent for about three months, or a security problem stays unfixed, tell the maintainer rather than
quietly carrying on.
