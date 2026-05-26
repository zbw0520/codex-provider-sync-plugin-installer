---
name: codex-provider-sync-plugin-installer
description: Install and enable a Codex plugin wrapper for Dailin521/codex-provider-sync. Use when the user wants to install, repair, package, or make callable from Codex the codex-provider-sync CLI/plugin, especially when npm install succeeded but Codex plugin list or plugin invocation cannot find it.
---

# Codex Provider Sync Plugin Installer

## Purpose

Use this skill to turn `Dailin521/codex-provider-sync` from a global CLI into a callable Codex plugin. The upstream repository publishes `codex-provider`, not a `.codex-plugin/plugin.json`, so Codex cannot discover it until a local marketplace wrapper plugin is created and installed.

## Quick Install

Run the bundled installer:

```bash
python3 scripts/install_codex_provider_sync_plugin.py
```

The script performs the full repair:

1. Verify `node` and `npm` are available, and require Node major version `24+`.
2. Install or update the upstream CLI:
   ```bash
   npm install -g git+https://github.com/Dailin521/codex-provider-sync.git
   ```
3. Create a local marketplace root at:
   ```text
   ~/.codex/local-marketplaces/provider-sync
   ```
4. Generate a wrapper plugin with:
   ```text
   plugins/codex-provider-sync/.codex-plugin/plugin.json
   plugins/codex-provider-sync/skills/codex-provider-sync/SKILL.md
   .agents/plugins/marketplace.json
   ```
5. Register the marketplace with `codex plugin marketplace add`.
6. Install and enable the plugin with `codex plugin add`.
7. Validate by running `codex plugin list` and `codex-provider status`.

## Manual Checks

Use these commands when debugging:

```bash
codex-provider status
codex plugin marketplace list
codex plugin list
```

The expected plugin list line is similar to:

```text
codex-provider-sync@codex-provider-sync (installed, enabled)
```

If the marketplace was previously created with a different name, the selector may be `codex-provider-sync@personal`; that is acceptable as long as it is installed and enabled.

## Invocation After Install

After installing, start a new Codex thread or restart the Codex app so the skill index refreshes. Then prompts like these should trigger the wrapper skill:

```text
Use codex-provider-sync to check my provider status.
Use codex-provider-sync to sync my Codex sessions to the current provider.
```

The wrapper skill should run `codex-provider status` first unless the user explicitly asks for a mutating command such as `sync`, `switch`, `restore`, or `prune-backups`.
