# MikroTik AI Studio — v0.1.0-alpha

Desktop RouterOS 7 engineering assistant. Experimental, not production-ready. Test on isolated MikroTik CHR first; no live RouterOS, AI API or GUI integration tests have been performed here.

## Run (Python 3.11–3.13 recommended)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Linux/macOS: `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && .venv/bin/python main.py`.

## Workflow

1. Enable SSH only on a trusted management network. Use a dedicated account with the minimum required rights. Verify the router host key fingerprint through a trusted independent source; enter it as SHA256:... . No automatic trust on first use.
2. Read the snapshot or open a local RSC file. Inspect and manually remove sensitive fields and identifying data before sending. RouterOS exports hide many secrets by default but not all sensitive information (including custom scripts, comments and addresses). Never send binary backups. The app does not guarantee automated sanitization. API credentials are held in memory only.
3. Choose an OpenAI-compatible provider and valid model, then enter a request. OpenAI, Ollama localhost, OpenRouter, DeepSeek and custom HTTPS endpoints use chat completions; compatibility and account entitlement are not tested. No direct Claude/Gemini native API in this release. Use local Ollama if configuration cannot leave your computer.
4. Review AI report and command preview. Save HTML, TXT or JSON; print HTML to PDF using a browser. AI output is untrusted and may be incorrect. Only structured DNS cache and selected service-disable operations can be executed. Manual JSON uses the same allowlist.
5. Approve an exact plan. Supply an encryption password and protected local directory. Both binary backup and text export must download through SFTP before applying. Keep the password in a password manager; RouterOS history may retain command parameters. Backups and reports can contain sensitive data. SHA-256/size checks do not prove restorability. Restore manually using RouterOS (binary restore can reboot the device).
6. The app attempts real SSH console Safe Mode (Ctrl-X), checks the prompt, applies at most eight validated operations, and verifies expected values from a separate SSH connection. Explicitly commit or abort. On errors it requests rollback, not a guarantee of restoration. Safe Mode requires supported terminal behavior; verify manually and allow for RouterOS timeout on disconnect. Do not make concurrent changes. No WAN/DNS reachability guarantee, arbitrary CLI, autonomous agent, firewall edits, or full restore automation in alpha.

Example manual plan:
```json
{"report":"Increase cache to 4 MiB","changes":[{"operation":"dns_cache_kib","value":4096}]}
```

## Tests
`python -m unittest discover -s tests -v` checks structured plan validation only.

## Downloads and publishing
See [Releases](https://github.com/A3omrani/MikroTikAIStudio/releases) and [Actions](https://github.com/A3omrani/MikroTikAIStudio/actions). The build workflow targets Windows, Ubuntu and macOS; binaries are unsigned. The first alpha release can be triggered by a push changing the workflow on main, a version tag push, or by manually running the workflow on main. Release assets appear only if the workflow succeeds. Actions and release write permissions must be enabled.

## Roadmap
API/REST transport, secure keyring, richer validated operations, restore wizard, configuration diff, PDF/Excel native export, multi-router dashboard, network tools, and integration tests against CHR.

RouterOS references: https://help.mikrotik.com/docs/spaces/ROS/pages/328155/Configuration+Management and https://help.mikrotik.com/docs/spaces/ROS/pages/40992852/Backup.

<!-- ui-design-concept -->
## UI design concept (illustration)

![AI-generated design concept, not an actual screenshot](docs/design-concepts/ui-concept.png)

This is an AI-generated design exploration with illustrative data and possible future features, not a screenshot or evidence of live testing. See the documentation above for current capabilities and limitations.
