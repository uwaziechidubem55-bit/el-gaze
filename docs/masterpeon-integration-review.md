# MasterPeon integration review

**Requested source:** `https://github.com/uwaziechidubem55-bit/Master-peon`  
**Vendored source:** `vendor/masterpeon/`  
**License:** GPL-3.0-or-later; preserve upstream copyright and license notices and audit third-party tool licenses before redistribution.

## Current code status

The modified MasterPeon source is present in the workspace. Payment routes, registration pages, Flutterwave code, and user registration UI are removed in the vendored worktree. Login remains required; the default EL gaze profile seeds one local admin account using a generated private password. Tier settings are configured for all included tiers with all tools and no artificial chat/tool quotas. The backend uses a closed CORS origin list, now including the native EL gaze origin.

Added an EL gaze-owned Compose profile, `vendor/masterpeon/docker-compose.el-gaze.yml`, which omits upstream Caddy and public ports 80/443, omits the phone-specific secret mount, stores app/database state in named volumes, leaves provider keys blank, and binds the authenticated API only to `127.0.0.1:7810`. `scripts/masterpeon_service.py` generates per-user random local admin/database/signing credentials in an XDG data directory with restrictive file permissions; it has explicit prepare, start, stop, status, and credentials operations. `el-gaze masterpeon up` asks for typed `START` confirmation and builds the optional image; it does not launch scans. The shell view also has same-origin local start/status/stop controls; starting requires a browser confirmation and its service request is consent-header gated. It now includes a login form (no registration), keeps the bearer token in page memory only, allows per-request disclosure acknowledgement before posting to the authenticated chat endpoint, and shows tool requests as pending rather than running them. The approval endpoint and direct admin tool console require authorization confirmation plus a scope string that must match target/file arguments when present, record an audit row, and ask for typed scope and explicit confirmation. The admin page exposes a latest-100 audit view; its bearer tokens are tab-scoped. A direct owner-tool endpoint was restored and now uses the same scoped authorization and audit requirements rather than silently bypassing the approval record. Typed EL requests can route/prefill this panel but do not bypass login or disclosure. `.dockerignore` keeps `.git`, `.env`, caches, and node modules out of the image build context.

**Not yet run:** Docker Compose build, container startup, admin authentication, API/CORS end-to-end checks, or any tool execution. This code is not a security certification and must not be exposed on a LAN/public interface.

## Security observations and residual risk

- The upstream terminal router executes arbitrary `/bin/sh -c` commands for authenticated accounts. The EL gaze Compose profile binds to loopback and keeps login required, but a compromised local browser/account or local malware can still reach a powerful service. Do not port-forward it or change the loopback bind.
- The container image is Kali-based, runs with upstream defaults, installs many dual-use tools from mutable upstream sources, and may run as root. No scan is run at install/start, but users must explicitly choose and authorize every assessment.
- PostgreSQL is not published to the host. Generated local-only secrets are not committed. Provider/LLM/payment credentials are blank and must not be copied from upstream examples.
- Keep generated credentials private. `el-gaze masterpeon credentials` intentionally displays them to the local user.
- CORS is not authentication. The API's bearer login remains necessary; the app is local-only as a separate defense-in-depth boundary. The typed scope/authorization confirmation is an audit and user-intent gate, not proof of ownership or a third-party authorization record; operators remain responsible for confirming written permission.

## Remaining code/verification tasks

1. Review all remaining tool executor and AI/policy code and ensure target-scope confirmation/audit expectations are clear without introducing fake capability claims.
2. Finish EL chat handoff and pending-tool review UX; keep authentication, per-request provider disclosure, and a distinct explicit authorization check before any scan/assessment approval.
3. Validate Compose interpolation and generated-secret behavior on the target Linux distribution, then build/start in the Linux VM. Confirm loopback-only bind, login required, CORS, stop/restart, persistent data, and no operation runs at startup.
4. Perform the VM-only tool execution checks only on a deliberately local, authorized lab target.

Until those VM checks pass, MasterPeon is **source-integrated with a local-only service profile in code**, not verified as runnable or ready for use.