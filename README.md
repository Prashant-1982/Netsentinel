# NetSentinel

**See Your Network. Understand the Problem. Take Action.**

![NetSentinel](docs/screenshots/02-dashboard.png)

[![Version](https://img.shields.io/badge/version-1.0.1-cyan.svg)](VERSION)
[![Backend](https://img.shields.io/badge/backend-FastAPI-009688.svg)](backend)
[![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20Vite-61DAFB.svg)](frontend)
[![Database](https://img.shields.io/badge/database-SQLite-003B57.svg)](backend)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

NetSentinel is a full-stack network monitoring, diagnosis, analytics, and
**authorized** network-management web application, initially built for a
college/campus-style test network. It gives a small network the visibility a
NOC dashboard would provide: which devices are up, how latency and packet
loss are trending, what changed, and an **evidence-based** explanation of why —
never a guessed root cause.

Every inference is labeled as an inference, simulated data is clearly tagged
as simulated, and device management runs through a mock controller that never
touches real hardware. Sentinel AI explains metrics computed from the database
rather than inventing numbers.

> **Release v1.0.1.** Stable, feature-complete build: 11 implementation phases,
> a UI/UX round, dark/light theme, and Groq-backed Sentinel AI with a
> rule-based fallback. The retired Groq default model was replaced with
> `openai/gpt-oss-120b`. No new dependencies in this release.

---

## Screenshots

All screenshots below were captured from the running v1.0.1 app with
real/demo data.

| | |
|---|---|
| **Login** | **Network Overview / Health Score** |
| ![Login](docs/screenshots/01-login.png) | ![Dashboard](docs/screenshots/02-dashboard.png) |
| **Devices** | **Incidents** |
| ![Devices](docs/screenshots/03-devices.png) | ![Incidents](docs/screenshots/04-incidents.png) |
| **Analytics** | **Topology** |
| ![Analytics](docs/screenshots/05-analytics.png) | ![Topology](docs/screenshots/06-topology.png) |
| **Sentinel AI** | **Demo Mode** |
| ![AI](docs/screenshots/07-ai-assistant.png) | ![Demo](docs/screenshots/08-demo-mode.png) |
| **Reports** | **Settings** |
| ![Reports](docs/screenshots/09-reports.png) | ![Settings](docs/screenshots/10-settings.png) |

## Quick start

```bash
# Backend
cd backend
cp .env.example .env          # set SECRET_KEY and DEFAULT_ADMIN_PASSWORD
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

The Vite dev server proxies `/api/*` to `http://localhost:8000`, so both must
run. Interactive API docs: http://localhost:8000/docs. See sections 7–9 for
configuration details.

---

## 1. What NetSentinel Is

A NOC-style (Network Operations Center) dashboard for monitoring an
authorized local network: device status, latency, packet loss, automatically
detected incidents with rule-based root-cause hints, and (in later phases)
topology, analytics, reporting, an AI explanation assistant, and authorized
device management via a pluggable controller adapter.

## 2. Problem Statement

Small networks (a lab, a classroom, a home office) rarely have visibility
into *why* something is slow or unreachable. NetSentinel gives a single
place to see device health, understand what changed, and get an
evidence-based (not guessed) explanation.

## 3. Features (by current status)

| Feature | Status |
|---|---|
| Admin login (JWT, bcrypt) | ✅ Implemented |
| App shell (sidebar/header, NOC theme) | ✅ Implemented |
| Network Health Score (transparent breakdown) | ✅ Implemented (backend + dashboard UI + info modal + 24h trend + sparkline) |
| Device discovery (ping sweep + ARP) | ✅ Implemented (backend + Devices UI) |
| Latency / packet-loss monitoring | ✅ Implemented (background scheduler + historical charts on Device Detail page) |
| Historical metrics storage | ✅ Implemented (`NetworkMetric` rows recorded every monitoring cycle) |
| Incident detection + root-cause rules | ✅ Implemented (backend rule engine + Incidents list/detail UI) |
| Analytics charts | ✅ Implemented (backend aggregation + Analytics page with 5 charts + 2 rankings) |
| Topology view | ✅ Implemented (React Flow, gateway-centered real graph + demo mode + search/status filters) |
| Reports | ✅ Implemented (generate on demand + browse + Markdown download) |
| Authorized management + audit log | ✅ Implemented (block/unblock/disconnect via mock controller + full Audit Logs page) |
| Sentinel AI assistant | ✅ Implemented (Groq by default, Anthropic supported, evidence-grounded, honest fallback) |
| Demo mode | ✅ Implemented (dedicated simulated device pool, 5 scenarios, clearly labeled everywhere) |
| Network page | ✅ Implemented (interfaces, monitoring status, manual discovery) |
| Settings page | ✅ Implemented (editable thresholds, live-applied, no restart needed) |
| Dark/Light theme | ✅ Implemented (functional first pass, see 10p) |
| Official logo + login splash animation | ✅ Implemented |

## 4. Architecture

```
Frontend (React + Vite + Tailwind)
        |
        v  REST (JSON over HTTP, JWT bearer auth)
FastAPI Backend
        |
        v
Services (health scoring implemented; discovery/monitoring/incidents/
          topology/reports/management/ai are interfaces + stubs so far)
        |
        v
SQLAlchemy models -> SQLite (netsentinel.db)
        |
        v (optional, future)
Infrastructure adapters: RouterController / AccessPointController /
SwitchController -- currently only MockController exists, and every
action it performs is labeled SIMULATED in the API response and audit log.
```

Device identity note: MAC addresses are **not** treated as a perfectly
stable identifier anywhere in this codebase, since modern devices can
randomize them. The UI should surface this rather than hide it.

## 5. Technology Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Uvicorn, SQLite
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, Recharts (added when analytics lands), lucide-react
- **Auth:** JWT bearer tokens, bcrypt password hashing (via passlib)
- **Testing:** pytest (backend)

## 6. Installation

### Prerequisites
- Python 3.11 or later
- Node.js 18 or later
- npm

### Clone / unzip the project, then:

```bash
cd netsentinel
```

## 7. Environment Variables

```bash
cd backend
cp .env.example .env
```

Open `.env` and at minimum:
- Set `SECRET_KEY` to a real random value:
  `python -c "import secrets; print(secrets.token_hex(32))"`
- Set `DEFAULT_ADMIN_PASSWORD` to something you'll actually use to log in.

Never commit `.env` — only `.env.example` is tracked in git.

## 8. How to Start the Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On first startup it creates `netsentinel.db` (SQLite) and a default admin
user from `DEFAULT_ADMIN_USERNAME` / `DEFAULT_ADMIN_PASSWORD` in `.env`.

Visit `http://localhost:8000/docs` for interactive API docs.

**If this fails:** copy the exact error message back — don't guess at a fix
without it. Common first-run issues are a Python version mismatch or a
missing system bcrypt dependency; the traceback will say which.

## 9. How to Start the Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. The Vite dev server proxies `/api/*` requests
to `http://localhost:8000` (configured in `vite.config.ts`), so both servers
need to be running.

Log in with the admin username/password you set in `backend/.env`.

## 10. Database Setup

No manual migration step is needed yet — `init_db()` runs
`Base.metadata.create_all()` on startup, which is sufficient while the
schema is still evolving during the hackathon. A proper migration tool
(Alembic) is listed under Future Improvements once the schema stabilizes.

## 10a. Phase 2 Notes — Device Discovery

- New backend dependency: `psutil` (for local interface detection). If you
  already had the backend running, stop it, run
  `pip install -r requirements.txt` again, then restart `uvicorn`.
- On the Devices page, the "Discover Devices" button POSTs to
  `/api/network/discover`, which pings every host in your detected local
  subnet and reads your OS's ARP table for MAC addresses.
- **Ping permissions:** on Linux/macOS, raw ICMP ping sometimes needs
  elevated privileges depending on how Python is installed; on Windows it
  usually works out of the box. If every scanned device comes back
  "offline" even though your network is fine, this is the likely cause —
  the discovery code is written to degrade to "unreachable" instead of
  crashing, so check the backend terminal for any permission-related
  warnings.
- Only run discovery against a network you're authorized to test (see
  below).

## 10b. Phase 3 Notes — Monitoring

- On backend startup, a background thread (`services/monitoring/scheduler.py`)
  automatically re-runs the same discovery/ping logic every
  `MONITOR_INTERVAL_SECONDS` (default 30s, configurable in `.env`). This
  never blocks the API — it's a separate thread with its own DB session per
  cycle.
- Every cycle writes a `NetworkMetric` row per device, which is what powers
  the new historical charts.
- New endpoint: `GET /api/network/monitoring/status` — reports the
  configured interval, last run time, last run summary, and last error (if
  any), so the UI/operator can tell the loop is alive without guessing.
- New endpoint: `GET /api/devices/{id}/metrics?range=1h|6h|24h|7d` — returns
  raw history plus current/average/min/max latency and packet loss for that
  window.
- New page: clicking a device name on the Devices table now opens
  `/devices/:id` — the Device Detail page — showing live stats and two
  charts (latency, packet loss) with a time-range switcher.
- **First few minutes will look sparse**: charts only have data from
  monitoring cycles that already ran, so right after starting the backend
  you may see "No metric history yet" until a couple of cycles complete.

## 10c. Health Engine Enhancements (this round)

- `HealthSnapshot` model: every monitoring cycle now also saves a snapshot
  of the health score, so history builds up automatically. **No new
  dependency, no `.env` change needed.**
- Dashboard health card:
  - **Info button** (ⓘ next to "Network Health") opens a modal explaining
    exactly how the score is computed - weights, current points per
    category, and score bands. Nothing about the calculation is hidden.
  - **Trend indicator**: shows "+X% from 24h ago" (or a note that there's
    not enough history yet, rather than a fake number).
  - **Sparkline**: small trend line next to the score once a few snapshots
    exist.
  - **Auto-refresh**: the dashboard now polls every 15 seconds, so you
    don't have to manually reload to see updated numbers.
- New reusable `Modal` and `ConfirmationDialog` components (used for the
  info modal now; `ConfirmationDialog` also now guards the Devices page's
  Block/Unblock buttons so a misclick can't trigger an action instantly -
  useful groundwork for later phases too, like incident response actions).
- New endpoints: `GET /api/network/health/history?hours=24` (used for the
  sparkline) and an enriched `GET /api/network/health` response
  (`weights`, `trend_pct`, `trend_reference`).

## 10d. Phase 5 Notes — Incident Engine

- New service: `services/incidents/detector.py` runs after every monitoring
  cycle (and after a manual "Discover Devices" click). It:
  - Flags devices as unhealthy against your configured thresholds
    (`LATENCY_WARNING_MS`/`CRITICAL_MS`, `PACKET_LOSS_WARNING_PCT`/`CRITICAL_PCT`
    in `.env`).
  - Groups unhealthy devices by subnet — 2+ unhealthy devices in the same
    /24 at once become **one** segment-level incident instead of several
    unrelated-looking ones.
  - Creates a device-specific incident for anything left over.
  - Auto-resolves incidents once their device(s) recover, with a timeline
    event.
  - Never spams duplicates — an already-open incident for the same
    device+problem is left alone until it resolves.
- `services/incidents/rules.py` is the rule-based root-cause engine.
  Every "possible cause" is worded as an inference ("Likely", "Possible",
  "Evidence suggests"), never a confirmed fact - matching the spec.
- New endpoints: `GET /api/incidents` (filter by `status`/`severity`),
  `GET /api/incidents/{id}` (full detail incl. timeline),
  `POST /api/incidents/{id}/acknowledge`, `POST /api/incidents/{id}/resolve`
  (both write an audit log entry).
- New pages: **Incidents** (list, filters, severity counts) and incident
  detail (Observed Evidence / Possible Cause / Recommended Action kept
  visually separate, plus a timeline and acknowledge/resolve buttons behind
  a confirmation dialog).
- New test file: `backend/tests/test_incident_detection.py` — run with
  `pytest` from the `backend` folder (inside your activated venv) to verify
  the detection/correlation/auto-resolve logic on a throwaway in-memory
  database. I could not run this myself in this sandbox (no `pytest`
  installed here either) — please run it and paste back the output.
- **To actually see an incident fire**, you'll need a device to go offline
  or exceed a threshold. Easiest test: temporarily lower
  `LATENCY_WARNING_MS`/`PACKET_LOSS_WARNING_PCT` in `.env` to something a
  real device on your network will exceed, or simply unplug/disconnect a
  test device and wait for the next monitoring cycle (up to
  `MONITOR_INTERVAL_SECONDS`). Demo Mode (Phase 11) will make this much
  easier by letting you trigger scenarios on demand — not built yet.

## 10e. Phase 6 Notes — Analytics

- New endpoint: `GET /api/analytics/summary?range=1h|6h|24h|7d|30d`. Buckets
  the selected time window into 24 equal segments in Python (not raw SQL
  date-truncation), so this works the same on SQLite now and PostgreSQL
  later without database-specific syntax.
- New **Analytics** page with: Network Health Over Time, Average Latency,
  Packet Loss, Online/Offline Samples (stacked area), Incidents Over Time
  (bar chart), and two rankings — Most Unstable Devices (by unreachable
  monitoring samples) and Highest Latency Devices (by average latency) —
  each linking to that device's detail page.
- **Honesty note baked into the UI**: the Online/Offline chart is labeled
  as counting monitoring *samples* per bucket, not unique devices, since a
  device that's checked every 30s contributes many samples - showing raw
  device counts per bucket would be misleading without a proper "distinct
  devices online in this window" query, which is a reasonable follow-up
  but out of scope for this pass.
- If a range shows no data, the page says so plainly rather than showing
  an empty/broken-looking chart - this'll be common on `7d`/`30d` until
  the app has actually been running that long.
- No new dependencies - same restart-only flow as Phase 5.

## 10f. Bugfix — Analytics 500 Error (timezone mismatch)

**Symptom:** Analytics page showed "Internal Server Error".

**Root cause:** SQLite has no real timezone-aware datetime type - every
timestamp is stored as a plain string. Model defaults and some endpoints
created timestamps with `datetime.now(timezone.utc)` (timezone-aware),
while values read back out of the database came back timezone-naive.
Analytics was the first place that did direct arithmetic between two
timestamps (bucketing a time range) instead of only using them inside a
SQL filter, and Python raises an error when you subtract an aware
datetime from a naive one.

**Fix:** `app/core/timeutils.py` now provides a single `utcnow()` helper
that always returns a naive-UTC datetime. All 14 previously-scattered
`datetime.now(timezone.utc)` call sites (models, discovery, monitoring,
incident detection, and the network/devices/incidents/analytics API
routes) now go through it, so every timestamp in the app is consistent.

**Action needed:** delete `backend/netsentinel.db` before restarting the
backend. It contains a mix of old (inconsistent-format) and new timestamps
from testing phases 2-6 before this fix, which could still cause parsing
errors on read. The database file recreates itself automatically on the
next startup - no data you need to keep is lost (just test devices,
metrics, and incidents from prior sessions).

## 10g. Bugfix — `range` shadowed Python's built-in function

**Found by you, with the exact fix.** `range` was used as a FastAPI query
parameter name in both `analytics.py` and `devices.py`'s metrics endpoint.
Inside `get_analytics_summary`, the code called the built-in `range(...)`
to build buckets - but since the parameter `range` shadowed it within that
function's scope, `range(BUCKET_COUNT)` tried to call the *string*
`"24h"` instead of the built-in, raising `TypeError: 'str' object is not
callable`. That was likely the real (or an additional) cause of the
500 error, on top of the timezone issue in 10f.

**Fix:** both endpoints now use `range_: str = Query(..., alias="range")`
- the Python variable is safely renamed while the API still accepts
`?range=24h` exactly as before, so no frontend change was needed for this
specific fix.

## 10h. Bugfix — timestamps displayed several hours off

**Symptom:** "Last Seen" and chart timestamps showed a time noticeably
earlier than the actual current time (matching the gap between UTC and
your local timezone).

**Root cause:** this was a side effect of the 10f timezone fix. Once the
backend started sending naive-UTC timestamps (no `Z`/offset suffix) to
stay internally consistent, the browser's `new Date(isoString)` started
interpreting those strings as *local* time instead of UTC - so a UTC
timestamp of "11:14" was displayed as "11:14 AM" instead of being
converted to your actual local time (e.g. "4:44 PM" in IST).

**Fix:** added `frontend/src/utils/time.ts` with a `parseUTC()` helper
that appends `Z` to any timestamp missing a timezone suffix before handing
it to `new Date(...)`, so every timestamp is correctly interpreted as UTC
and converted to local time for display. Applied everywhere the frontend
parses a backend timestamp (Devices, Device Detail, Analytics, Incident
Card, Incident Timeline).

## 10i. Phase 7 Notes — Topology

- **New npm dependency: `reactflow`.** Run `npm install` again in the
  `frontend` folder before starting it this time.
- New backend service `services/topology/gateway.py` detects your
  machine's real default gateway IP (parses `ip route`/`route -n
  get default`/`route print` depending on OS) - this is the one topology
  relationship we can know for certain, not a guess.
- `services/topology/service.py` builds the graph: every discovered
  device connects to that gateway, since that's the real path traffic
  takes on a flat subnet. **This is explicitly not a claim about physical
  switch/access-point wiring** - the Topology page's info banner says so,
  matching the "don't fabricate topology" requirement in the spec.
- If gateway detection fails (unsupported OS, permissions, etc.), the page
  says so plainly and offers **Demo Topology** - clearly-labeled simulated
  data (Gateway → Switch/AP → devices) showing what a richer topology
  would look like with real switch-level data.
- New endpoint: `GET /api/topology?demo=true|false`.
- Device nodes get a best-effort type icon (laptop/phone/desktop/etc.)
  guessed from the hostname - explicitly not authoritative, most devices
  will just show as a generic "device" icon rather than risk a wrong
  guess.
- Clicking a real device node navigates to its Device Detail page.

## 10j. Topology Update — Search & Filters

Per your feedback: with many devices, the tree topology got too wide to
find a specific one. Added, no new dependency:

- **Search box**: filter by device name or IP.
- **Status filter chips**: All Devices / Online / Offline / Warning / Has
  Incident (the last one checks against currently-open incidents).
- Gateway/switch/AP infrastructure nodes always stay visible so the tree
  structure doesn't break - only device leaf nodes are filtered.
- Shows a "Showing X of Y devices" count when a filter is active, and a
  clear empty state if nothing matches.

## 10k. Phase 8 Notes — Reports

- New `Report` model - each generated report is a saved snapshot (not
  recomputed on every view), so past reports stay stable even as new
  monitoring data comes in.
- `services/reports/generator.py` reuses the same aggregation approach as
  Analytics (real stored metrics/incidents/health snapshots) plus
  rule-based (not AI) recommendations - same honesty principle as the
  incident root-cause engine.
- New endpoints: `POST /api/reports/generate` (`{"period": "24h"|"7d"|"30d"}`),
  `GET /api/reports` (list), `GET /api/reports/{id}` (detail),
  `GET /api/reports/{id}/download` (file download).
- **Download format is Markdown (.md), not PDF.** PDF generation needs an
  extra dependency (`reportlab` or similar) that couldn't be installed or
  verified in this sandbox - see the top of this README for why. Markdown
  needs zero new dependencies, downloads and opens cleanly anywhere, and
  the underlying data model doesn't need to change if PDF export is added
  later.
- New pages: **Reports** (generate + browse list) and **Report Detail**
  (professional layout: summary stats, most-affected devices table,
  recommendations).
- No new pip/npm dependencies for this phase - only Topology's `reactflow`
  (added last round) needs `npm install` if you haven't already.

## 10l. Phase 9 Notes — Management

- **Disconnect** is new: unlike Block, it doesn't set any persistent state
  on the device (`is_blocked` is untouched) - it's framed as a one-time
  forced disconnect. Like Block/Unblock, it goes through the same
  `MockController` and is clearly labeled simulated in both the API
  response and the audit log.
- New endpoint: `POST /api/devices/{id}/disconnect`.
- New endpoint: `GET /api/audit-logs` (filter by `action`/`actor`).
- New **Audit Logs** page (sidebar) - a table of every management action
  ever taken, with a filter by action type. Every Block/Unblock/Disconnect
  and every Incident Acknowledge/Resolve writes an entry here, regardless
  of success/failure/simulated outcome.
- No new dependencies this round.

## 10m. Phase 10 Notes — Sentinel AI

- **Key design choice for honesty:** the "Evidence" shown for every answer
  is always computed directly from the database by
  `services/ai/context_builder.py` - the AI model is never asked to report
  metrics itself, only to explain evidence it's handed. This means the AI
  can't hallucinate a latency number or incident that doesn't exist, and
  the Evidence panel stays trustworthy even if the AI response is off.
- If your question names a device (by name or IP), the context focuses on
  that device's recent metrics and related incidents; otherwise it's a
  network-wide summary (health score, open incidents).
- **No AI key configured?** The assistant doesn't fail or pretend to be
  AI-powered - `services/ai/assistant.py` falls back to the existing
  rule-based incident engine's own analysis for the focused device (if an
  incident exists for it), or a plain "not configured, here's how to
  enable it" message otherwise. The UI shows a clear banner explaining
  this, matching the "graceful fallback mode with clear configuration
  message" requirement.
- **To enable real AI answers:** the default provider is **Groq**. Set
  `GROQ_API_KEY` in `backend/.env` (get one free at
  [console.groq.com/keys](https://console.groq.com/keys)), then restart
  the backend. `GROQ_MODEL` defaults to `llama-3.3-70b-versatile` - change
  it if you want a different Groq model. **Never commit a real key** -
  `.env` is gitignored; only `.env.example` (with blank values) is
  tracked.
- **Switching providers:** set `AI_PROVIDER=anthropic` in `.env` and fill
  in `ANTHROPIC_API_KEY` instead - Anthropic support is still fully there,
  just not the default anymore. `services/ai/assistant.py` is written as
  an adapter (`_call_groq`, `_call_anthropic`) so adding a third provider
  later is a small, contained change, not a rewrite.
- No new dependency either way - `httpx` (already in `requirements.txt`
  since Phase 1) talks to both providers' REST APIs directly.
- New endpoint: `POST /api/ai-assistant/ask` (`{"question": "..."}`).
- New **Sentinel AI** page: chat-style transcript, example question chips,
  Summary/Possible Cause/Recommended Steps sections (same visual language
  as Incident Detail), and a collapsible raw-evidence panel for full
  transparency into what the answer was grounded in.
- The assistant never calls any management endpoint (block/unblock/
  disconnect) - it only reads data and returns text, per the spec's
  requirement that it not autonomously execute administrative actions.

## 10n. Phase 11 Notes — Demo Mode, plus two bugs I found and fixed along the way

- **New demo device pool**: 5 fixed devices on a dedicated `10.99.99.x`
  range (never overlaps a real home/office subnet), all flagged
  `is_simulated=True`. Created once, reused every time - `POST
  /api/demo/scenario` is idempotent.
- **5 scenarios** (`GET /api/demo/status` for the list): Normal Network,
  Simulate High Latency, Simulate Packet Loss, Simulate Device Offline,
  Simulate Network Segment Failure. Each immediately re-runs incident
  detection and records a health snapshot, so the Dashboard/Incidents/
  Analytics all reflect the change right away - no waiting for the next
  30s monitoring cycle, which matters for a live demo.
- **Segment Failure** takes 3 demo devices offline at once, which
  triggers the *same* subnet-correlation logic from Phase 5's real
  incident engine - not special-cased demo logic, so what you see in the
  demo is genuinely how the real engine behaves.
- **Bug I found while building this**: the background monitoring loop's
  "mark stale devices offline" logic would have marked every demo device
  offline on the very next real monitoring cycle, since they're never
  part of a real network scan. Fixed in `services/discovery/service.py`
  by excluding `is_simulated` devices from that check.
- **Bug I found while building this**: the `Incident.is_simulated` field
  existed since Phase 5 but was never actually set to `True` - so past
  "simulated" incidents weren't distinguishable from real ones anywhere.
  Fixed in `services/incidents/detector.py`, and added visible "Demo"/
  "Simulated" tags on the Devices table, Incident cards, and Incident
  Detail page (previously the field existed in the API but nothing in the
  UI showed it - not a functional bug, just an honesty gap the spec
  explicitly asks to avoid: "simulated data must be clearly identified...
  in the UI").
- New **Demo Mode** page (sidebar) - one-click scenario buttons, last
  result summary, and a banner explaining demo devices never touch real
  data.
- New tests: `backend/tests/test_demo_scenarios.py` (6 tests covering
  idempotency, simulated flagging, incident creation/resolution, and
  segment correlation) - please run `pytest` and paste the output, same as
  Phase 5's tests.
- No new dependencies.

## 10o. Bugfix — `ValueError: password cannot be longer than 72 bytes`

**Symptom:** login/signup fails with this error even for a short password.

**Root cause:** `passlib==1.7.4` misdetects the version format of
`bcrypt>=4.1`, which breaks its internal password-length check and makes
it raise this error regardless of actual password length.

**Fix:** `requirements.txt` now explicitly pins `bcrypt==4.0.1` (the last
version `passlib==1.7.4` reads correctly). If you already had a venv set
up before this fix, just run `pip install "bcrypt==4.0.1"` in it directly
- no need to recreate the whole environment.

## 10p. UI/UX Round — Logo, Theme, Network/Settings Pages, Topology Spacing, Login Splash

- **Official logo**: your uploaded artwork was cropped (icon only, text
  removed) and its background made transparent with Pillow, saved to
  `frontend/public/logo.png`. It now appears in the sidebar (top-left,
  clickable → goes to Dashboard) and the login page, using the existing
  `Logo` component - no code changes needed there, just the asset file.
- **Dark/Light theme toggle**: real, working, not cosmetic-only. Added a
  `ThemeContext` (persisted in `localStorage`, respects OS preference on
  first visit) with a toggle in the Header (top-right, sun/moon icon) and
  in Settings. Implementation note: rather than editing every one of the
  ~30 component files, the custom `base`/`accent` colors and Tailwind's
  built-in `slate` text scale were converted to CSS-variable-driven colors
  (`index.css` defines `:root` for dark, `[data-theme="light"]` for
  light), and literal `border-white/x` / `bg-white/x` overlay classes
  were replaced app-wide with a new theme-aware `line` color. This is a
  **functional first pass** covering all major surfaces (backgrounds,
  panels, text, borders, accents) - status colors (green/amber/red) stay
  fixed on purpose. Expect to fine-tune specific shades during your
  planned UI polish pass.
- **Network page** (was a placeholder): now shows auto-detected local
  interfaces, background monitoring status (interval/last run/errors),
  system info, and a "Run Discovery Now" button - all from endpoints that
  already existed (`/api/network/interfaces`, `/api/network/monitoring/status`,
  `/api/system/status`), just not wired to a page before.
- **Settings page** (was a placeholder): now genuinely functional, not
  just informational. Monitoring interval and latency/packet-loss
  thresholds are **editable and take effect immediately** - no backend
  restart. New `RuntimeSettings` DB table stores admin overrides;
  `services/settings/runtime.py` merges them with `.env` defaults, and the
  background monitoring loop, incident detector, and Devices page filters
  all now read from this instead of the static startup config. Read-only
  info (network range, AI/Sentinel status, network controller) is shown
  separately since those aren't safely hot-editable. New endpoints:
  `GET`/`PUT /api/settings`.
- **Topology spacing fix**: with few devices, React Flow's `fitView` was
  zooming in aggressively (since the bounding box of 1-2 nodes is tiny),
  making them appear far apart and requiring heavy scrolling. Fixed with
  a capped `maxZoom` on `fitViewOptions` and spacing that scales down for
  small graphs.
- **Login splash animation**: after a successful login, a full-screen
  splash shows the logo with a revolving cyan glow ring around it
  (~1.1s), then zooms and fades to transparent (~0.85s) before entering
  the Dashboard. Pure CSS keyframes (`ns-revolve`, `ns-zoom-fade` in
  `index.css`) - no animation library dependency added.
- No new pip/npm dependencies.

## 10q. AI Provider Switch — Anthropic → Groq (default)

- `AI_PROVIDER` in `.env` now controls which backend Sentinel AI calls -
  `groq` (new default) or `anthropic`.
- New config fields: `GROQ_API_KEY`, `GROQ_MODEL` (default
  `openai/gpt-oss-120b`; see 10r for why the old default was retired).
  `ANTHROPIC_API_KEY`/`AI_MODEL` still exist for `AI_PROVIDER=anthropic`.
- `Settings.ai_configured` and the new `Settings.active_ai_model` property
  now check whichever provider is currently selected, so `/api/settings`
  and `/api/system/status` correctly reflect it either way.
- **A live API key was shared in chat during this request.** Per standard
  practice (and this project's own "never hardcode secrets" rule from
  section 32), it was **not** written into any file, including
  `.env.example` - secrets never belong in code or templates that get
  shared/zipped. Paste your key directly into your own local
  `backend/.env` (which is gitignored and never leaves your machine).

## 10r. Bugfix — Groq 404 (`llama-3.3-70b-versatile` decommissioned)

**Symptom:** Sentinel AI showed "Sentinel AI request failed (HTTP 404)"
with a fallback response, even with a valid Groq API key.

**Root cause:** Groq decommissioned `llama-3.3-70b-versatile` on August
16, 2026 (confirmed via Groq's own deprecation notices). The default
`GROQ_MODEL` this project shipped with pointed at that retired model, so
every request 404'd with "model does not exist."

**Fix:** Default changed to `openai/gpt-oss-120b` - Groq's own recommended
replacement - in both `app/core/config.py` and `.env.example`. If you
already have a `backend/.env` file with the old model name, update
`GROQ_MODEL=openai/gpt-oss-120b` there too (copying a fresh
`.env.example` won't overwrite your existing `.env`). Since Groq's model
lineup changes fairly often, if this happens again check
[console.groq.com/docs/deprecations](https://console.groq.com/docs/deprecations)
for the current recommended model and update `GROQ_MODEL` in your `.env`.

## 11. Test Network Setup

NetSentinel is meant to monitor a network you control and are authorized to
test, e.g.:

```
            TEST ROUTER / HOTSPOT
                    |
        +-----------+-----------+
        |           |           |
   NetSentinel   Phone A     Laptop B
     Laptop
```

Do not point discovery/monitoring at a network you don't have permission to
scan.

## 12. Demo Mode

Implemented (Phase 11). The `/demo` control panel triggers simulated scenarios
(device offline, high latency, packet loss, segment failure) on a dedicated
`10.99.99.x` device pool, so incident detection can be demonstrated reliably
without needing real network faults. All demo devices, metrics, and incidents
are flagged `is_simulated` and tagged **Demo / Simulated** in the UI.

## 13. Router / Controller Integration

`app/services/management/controller.py` defines the `NetworkController`
interface. Only `MockController` exists today — it never touches real
network hardware and every result it returns is marked `simulated: true`.
A real adapter (e.g. for a specific router's API) can be added later by
implementing the same interface and swapping it in inside
`get_active_controller()`.

## 14. AI Configuration (Sentinel AI)

Implemented (Phase 10). Set `AI_PROVIDER=groq` (default) with `GROQ_API_KEY`,
or `AI_PROVIDER=anthropic` with `ANTHROPIC_API_KEY`, in `backend/.env` and
restart the backend. With no key, `/api/system/status` reports
`ai_configured: false` and the assistant falls back to rule-based analysis
instead of pretending to be AI-powered. Evidence is always computed from the
database, so the AI cannot invent metrics or incidents.

## 15. Security Limitations

- This is a hackathon-grade prototype, not a hardened production system.
- Passwords are bcrypt-hashed; nothing is stored in plaintext.
- There is currently one role (admin) — no per-user permission system.
- The only "device management" implementation is a mock/simulated
  controller. No real network device is ever blocked, disconnected, or
  otherwise modified by this codebase as it stands.
- Do not point discovery/monitoring/management features at any network or
  device you are not authorized to test.

## 16. Future Improvements

- Alembic migrations instead of `create_all()`
- Proper many-to-many table for incident <-> affected devices (currently a
  comma-separated string column, kept simple for the MVP)
- WebSocket/SSE push for real-time dashboard updates (currently polling)
- Real router/AP/switch controller adapter(s)
- Role-based access control beyond a single admin account
- PostgreSQL support (the code is already structured so this is a
  `DATABASE_URL` change, not a rewrite)

---

## Project Structure

```
netsentinel/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/            # auth, devices, network, system routes
│   │   ├── core/            # config, security, auth dependency
│   │   ├── database/        # SQLAlchemy engine/session
│   │   ├── models/          # User, Device, NetworkMetric, Incident(Event), AuditLog
│   │   ├── schemas/         # Pydantic request/response models
│   │   └── services/
│   │       ├── health/      # transparent health-scoring engine
│   │       └── management/  # NetworkController interface + MockController
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/      # Sidebar, Header, StatCard, Logo
│   │   ├── layouts/         # AppShell
│   │   ├── pages/           # Login, Dashboard, ComingSoon (placeholder)
│   │   ├── services/        # api.ts (fetch wrapper + auth token storage)
│   │   └── types/
│   ├── public/               # drop your logo.png here
│   └── package.json
├── reports/
├── docs/
│   └── screenshots/        # v1.0.1 UI screenshots used above
├── README.md
├── VERSION                 # 1.0.1
├── LICENSE
└── .gitignore
```
