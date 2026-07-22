# Contributing to HMBridge

Thanks for helping improve HMBridge.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Optional local Git hooks:

```bash
python -m pip install pre-commit
pre-commit install
```

## Workflow

1. Create or select an issue.
2. Branch from `develop` using a focused name such as `feature/xmlrpc-server` or `fix/mqtt-reconnect`.
3. Keep changes small and add tests.
4. Run the complete local check:

```bash
ruff check .
ruff format --check .
pytest
```

5. Open a pull request into `develop`.

The `main` branch is reserved for stable releases. Release pull requests merge `develop` into `main`.

## Commit messages

Use short imperative messages, for example:

```text
Add MQTT reconnect handling
Fix LEVEL conversion for zero brightness
Document Shelly Gen3 status payload
```

## Design principles

- Local-first and cloud-independent
- Explicit configuration over hidden magic
- Small and testable plugin interfaces
- Stable Homematic-facing behavior
- No secrets in source code, logs, examples or issues
- Backward-compatible configuration whenever practical

## New integrations

A device integration should include:

- protocol or API reference
- example status and command payloads
- mapping to Homematic channels and datapoints
- behavior when the external device is offline
- tests for parsing and command generation
- sanitized example configuration

## Security issues

Do not publish vulnerabilities, credentials or private network details in a public issue. Follow `SECURITY.md`.
