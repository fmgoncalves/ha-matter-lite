# rs-matter-server

An unofficial, lightweight Matter server for machines that cannot run the official one (1 GB of RAM or less).
It is a young hobby project: use the official Matter Server if you have 2 GB or more.

## Before the first start

The server runs as uid 65532 and cannot write to the root-owned folder Home Assistant creates.
Over SSH, with your app id (see the app page URL, for example `a1b2c3d4_rs_matter_server`):

    mkdir -p /addon_configs/<app id>
    chown 65532:65532 /addon_configs/<app id>
    chmod 700 /addon_configs/<app id>

On a 1 GB machine, install and update over SSH with Core stopped (use `ha addons` if `ha apps` is unknown):

    ha store reload
    ha core stop
    ha apps install <app id>
    ha core start

## Connecting Home Assistant

1. Stop or uninstall the official Matter Server. Both use the same ports.
2. Start this app and check its log.
3. Add the **Matter** integration by hand with `ws://localhost:5580/ws`. Decline the official Matter Server.
4. Pair devices with the Home Assistant phone app, which uses the phone's Bluetooth. Thread devices also need a
   Thread border router.

## Backups

The storage folder holds the Matter keys. Losing it means pairing every device again. It is included in this app's
backups. **After a restore, run the `chown` line again with `-R`**, because restored files belong to root.

## If it does not start

| Log message | Cause |
| --- | --- |
| `must be writable by the user the server runs as` | The `chown` step is missing |
| `no interface is up with an IPv6 address` | IPv6 is off on the host's network |
| Port 5540 or 5580 already in use | Another Matter server is running |
