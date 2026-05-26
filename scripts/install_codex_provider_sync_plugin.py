#!/usr/bin/env python3
"""Install Dailin521/codex-provider-sync as a callable Codex plugin wrapper."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


PLUGIN_NAME = "codex-provider-sync"
MARKETPLACE_NAME = "codex-provider-sync"
UPSTREAM_REPO = "https://github.com/Dailin521/codex-provider-sync"
NPM_SPEC = f"git+{UPSTREAM_REPO}.git"


WRAPPER_SKILL = """---
name: codex-provider-sync
description: Use the local codex-provider-sync CLI to diagnose or repair Codex provider metadata, especially when Codex sessions disappear after switching model_provider. Trigger when the user asks to use codex-provider-sync, codex-provider, provider sync, repair Codex history visibility, run provider status, sync Codex sessions, switch Codex providers, restore provider-sync backups, or prune provider-sync backups.
---

# Codex Provider Sync

Use this skill when the user wants Codex to run the locally installed `codex-provider` CLI from `Dailin521/codex-provider-sync`.

## Commands

- Read-only diagnosis:
  ```bash
  codex-provider status
  ```
- Synchronize historical session metadata to the current provider:
  ```bash
  codex-provider sync
  ```
- Synchronize to a specific provider:
  ```bash
  codex-provider sync --provider <provider-id>
  ```
- Switch the root `model_provider` and then synchronize metadata:
  ```bash
  codex-provider switch <provider-id>
  ```
- Restore a tool-created backup:
  ```bash
  codex-provider restore <backup-dir>
  ```
- Keep only recent provider-sync backups:
  ```bash
  codex-provider prune-backups --keep <n>
  ```

## Workflow

1. Run `codex-provider status` first unless the user has explicitly requested a specific mutating command.
2. Summarize the current provider, configured providers, rollout counts, SQLite repair needs, and encrypted content warnings.
3. For `sync`, `switch`, `restore`, or `prune-backups`, explain that the command mutates `~/.codex` metadata and relies on the tool's backup directory at `~/.codex/backups_state/provider-sync`.
4. After a mutating command, run `codex-provider status` again and report what changed.

## Notes

- The CLI fixes visibility metadata; it does not modify message contents, login state, `auth.json`, or encrypted conversation payloads.
- If status reports `encrypted_content` from another provider/account, visibility can often be repaired, but continuing or compacting those histories may still fail.
- If SQLite is locked, ask the user to close other Codex windows or app-server processes and rerun the command.
"""


def run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(args))
    return subprocess.run(args, check=check, text=True, capture_output=True)


def require_executable(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"Missing required executable on PATH: {name}")
    return path


def require_node_24() -> None:
    require_executable("node")
    require_executable("npm")
    result = run(["node", "-v"])
    version = result.stdout.strip()
    match = re.match(r"^v(\d+)\.", version)
    if not match:
        raise SystemExit(f"Could not parse Node version: {version}")
    major = int(match.group(1))
    if major < 24:
        raise SystemExit(
            f"codex-provider-sync requires Node 24+. Found {version}. "
            "Upgrade Node before running this installer."
        )


def codex_home_from_env() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser().resolve()


def installed_package_version() -> str:
    result = run(["npm", "list", "-g", "--depth=0", "--json", "codex-provider-sync"], check=False)
    if result.returncode != 0 and not result.stdout.strip():
        return "0.0.0"
    try:
        payload = json.loads(result.stdout)
        return payload["dependencies"]["codex-provider-sync"]["version"]
    except Exception:
        return "0.0.0"


def install_cli() -> str:
    require_node_24()
    run(["npm", "install", "-g", NPM_SPEC])
    require_executable("codex-provider")
    return installed_package_version()


def plugin_manifest(version: str) -> dict:
    return {
        "name": PLUGIN_NAME,
        "version": version,
        "description": "Use the local codex-provider-sync CLI to diagnose and repair Codex provider metadata.",
        "author": {
            "name": "Dailin521",
            "url": "https://github.com/Dailin521",
        },
        "homepage": UPSTREAM_REPO,
        "repository": UPSTREAM_REPO,
        "license": "MIT",
        "keywords": ["codex", "provider", "sessions", "sync"],
        "skills": "./skills/",
        "interface": {
            "displayName": "Codex Provider Sync",
            "shortDescription": "Repair Codex session visibility after provider changes.",
            "longDescription": (
                "Wraps the local codex-provider command so Codex can inspect provider metadata, "
                "synchronize session visibility, switch the configured model_provider, restore "
                "tool-created backups, and prune old provider-sync backups."
            ),
            "developerName": "Dailin521",
            "category": "Coding",
            "capabilities": ["Read", "Write"],
            "websiteURL": UPSTREAM_REPO,
            "defaultPrompt": [
                "Check my Codex provider sync status",
                "Sync my Codex sessions to the current provider",
                "Switch Codex provider and repair session visibility",
            ],
            "brandColor": "#2563EB",
        },
    }


def marketplace_manifest() -> dict:
    return {
        "name": MARKETPLACE_NAME,
        "interface": {"displayName": "Codex Provider Sync"},
        "plugins": [
            {
                "name": PLUGIN_NAME,
                "source": {"source": "local", "path": f"./plugins/{PLUGIN_NAME}"},
                "policy": {
                    "installation": "AVAILABLE",
                    "authentication": "ON_INSTALL",
                },
                "category": "Coding",
            }
        ],
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_wrapper_plugin(marketplace_root: Path, version: str) -> None:
    plugin_root = marketplace_root / "plugins" / PLUGIN_NAME
    write_json(plugin_root / ".codex-plugin" / "plugin.json", plugin_manifest(version))
    skill_root = plugin_root / "skills" / PLUGIN_NAME
    skill_root.mkdir(parents=True, exist_ok=True)
    (skill_root / "SKILL.md").write_text(WRAPPER_SKILL, encoding="utf-8")
    write_json(marketplace_root / ".agents" / "plugins" / "marketplace.json", marketplace_manifest())


def marketplace_already_registered(marketplace_root: Path) -> bool:
    result = run(["codex", "plugin", "marketplace", "list"], check=False)
    combined = f"{result.stdout}\n{result.stderr}"
    return str(marketplace_root) in combined or MARKETPLACE_NAME in combined


def ensure_marketplace_registered(marketplace_root: Path) -> None:
    require_executable("codex")
    if marketplace_already_registered(marketplace_root):
        print(f"Marketplace already registered: {marketplace_root}")
        return
    result = run(["codex", "plugin", "marketplace", "add", str(marketplace_root)], check=False)
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or result.stdout.strip())


def resolve_plugin_selector() -> str:
    result = run(["codex", "plugin", "list"])
    pattern = re.compile(rf"\b{re.escape(PLUGIN_NAME)}@([^\s]+)")
    matches = pattern.findall(result.stdout)
    if not matches:
        raise SystemExit("Plugin appears missing from `codex plugin list` after marketplace registration.")
    if MARKETPLACE_NAME in matches:
        return f"{PLUGIN_NAME}@{MARKETPLACE_NAME}"
    return f"{PLUGIN_NAME}@{matches[0]}"


def install_codex_plugin() -> str:
    selector = resolve_plugin_selector()
    run(["codex", "plugin", "add", selector])
    return selector


def verify_install(selector: str) -> None:
    plugin_list = run(["codex", "plugin", "list"]).stdout
    expected = f"{selector} (installed, enabled)"
    if expected not in plugin_list:
        raise SystemExit(f"Plugin was not reported as installed and enabled: {selector}")
    run(["codex-provider", "status"])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--codex-home",
        type=Path,
        default=codex_home_from_env(),
        help="Codex home directory. Defaults to CODEX_HOME or ~/.codex.",
    )
    parser.add_argument(
        "--marketplace-root",
        type=Path,
        default=None,
        help="Local marketplace root. Defaults to <codex-home>/local-marketplaces/provider-sync.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    codex_home = args.codex_home.expanduser().resolve()
    marketplace_root = (
        args.marketplace_root.expanduser().resolve()
        if args.marketplace_root
        else codex_home / "local-marketplaces" / "provider-sync"
    )

    version = install_cli()
    write_wrapper_plugin(marketplace_root, version)
    ensure_marketplace_registered(marketplace_root)
    selector = install_codex_plugin()
    verify_install(selector)

    print()
    print(f"Installed and enabled {selector}")
    print("Start a new Codex thread or restart Codex App if the plugin is not visible immediately.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(exc.stderr or exc.stdout or str(exc))
        raise SystemExit(exc.returncode)
