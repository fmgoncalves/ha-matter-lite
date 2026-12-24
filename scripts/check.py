#!/usr/bin/env python3
"""Checks for this repository. Needs PyYAML.

  check.py                 local invariants, plus the pinned image on ghcr.io
  check.py --offline       local invariants only
  check.py --latest        compare the pinned version with upstream's latest release
  check.py --ha-client     the Matter client requirement of the current stable Home Assistant
  check.py --app-id URL    the app id Home Assistant derives from a repository URL
"""
import hashlib
import json
import pathlib
import sys
import urllib.request

APP = pathlib.Path(__file__).resolve().parent.parent / "rs_matter_server"
ARCH = {"aarch64": "arm64", "amd64": "amd64"}
MAX_DOWNLOAD_MB = 40
INDEX = "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"
MANIFEST = "application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json"


def fetch(url, headers=None):
    request = urllib.request.Request(url, headers={"User-Agent": "ha-matter-lite-check", **(headers or {})})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def app_id(url):
    # Same as get_hash_from_repository() in Home Assistant Supervisor.
    return hashlib.sha1(url.lower().encode()).hexdigest()[:8] + "_rs_matter_server"


def local_errors(config, pin, changelog):
    env = config.get("environment", {})
    maps = [m for m in config.get("map", []) if isinstance(m, dict)]
    rules = [
        (config.get("version") == pin["version"], "config.yaml and upstream.json versions differ"),
        (config.get("image") == f"ghcr.io/{pin['repo']}", "image is not the upstream image"),
        (config.get("slug") == "rs_matter_server", "slug changed: existing installs would lose their storage"),
        (config.get("host_network") is True, "host_network must be true"),
        (config.get("boot") == "manual", "boot must stay manual"),
        (maps == [{"type": "app_config", "read_only": False}], "storage must be a writable app_config map"),
        (env.get("STORAGE_PATH") == "/config", "STORAGE_PATH must be /config"),
        (env.get("LISTEN_ADDRESS") == "127.0.0.1:5580", "the API has no login: LISTEN_ADDRESS must be loopback"),
        (all(isinstance(v, str) for v in env.values()), "environment values must be quoted strings"),
        (set(config.get("arch", [])) <= set(ARCH), "unknown architecture"),
        (f"## {pin['version']}\n" in changelog, "CHANGELOG.md has no entry for this version"),
    ]
    return [message for ok, message in rules if not ok]


def image_errors(config, pin):
    repo, errors = pin["repo"], []
    token = json.loads(fetch(f"https://ghcr.io/token?scope=repository:{repo}:pull"))["token"]

    def manifest(ref, accept):
        return fetch(f"https://ghcr.io/v2/{repo}/manifests/{ref}", {"Authorization": f"Bearer {token}", "Accept": accept})

    raw = manifest(pin["version"], INDEX)
    digest = "sha256:" + hashlib.sha256(raw).hexdigest()
    if digest != pin["index_digest"]:
        errors.append(f"tag {pin['version']} is {digest}, not the pinned digest")
    images = {m["platform"]["architecture"]: m["digest"] for m in json.loads(raw)["manifests"]}
    for arch in config["arch"]:
        if ARCH[arch] not in images:
            errors.append(f"no {arch} image")
            continue
        size = sum(layer["size"] for layer in json.loads(manifest(images[ARCH[arch]], MANIFEST))["layers"]) / 1e6
        print(f"{arch}: {size:.1f} MB download")
        if size > MAX_DOWNLOAD_MB:
            errors.append(f"{arch} download is over {MAX_DOWNLOAD_MB} MB")
    return errors


def main():
    args = sys.argv[1:]
    if args[:1] == ["--app-id"] and len(args) == 2:
        print(app_id(args[1]))
        return 0
    pin = json.loads((APP / "upstream.json").read_text())
    if args == ["--latest"]:
        latest = json.loads(fetch(f"https://api.github.com/repos/{pin['repo']}/releases/latest"))
        print(f"pinned {pin['version']}, latest {latest['tag_name'].lstrip('v')} ({latest['published_at'][:10]})")
        print(f"https://github.com/{pin['repo']}/compare/v{pin['version']}...{latest['tag_name']}")
        return 0
    if args == ["--ha-client"]:
        core = json.loads(fetch("https://version.home-assistant.io/stable.json"))["homeassistant"]["default"]
        manifest = json.loads(fetch(
            f"https://raw.githubusercontent.com/home-assistant/core/{core}/homeassistant/components/matter/manifest.json"))
        print(next(r for r in manifest["requirements"] if r.startswith("matter-python-client")))
        return 0
    if args not in ([], ["--offline"]):
        print(__doc__)
        return 2
    import yaml

    config = yaml.safe_load((APP / "config.yaml").read_text())
    errors = local_errors(config, pin, (APP / "CHANGELOG.md").read_text())
    if not args:
        errors += image_errors(config, pin)
    for error in errors:
        print("ERROR:", error)
    print("failed" if errors else "ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
