#!/usr/bin/env bash
# PRITHVIX — read-only demo pre-flight.
# Verifies the API, database, web routes and the teacher's live demo state.
# Prints no secrets. Safe to run repeatedly.
#
# Usage:  ./scripts/demo-preflight.sh
#         API_URL=http://127.0.0.1:8000 WEB_URL=http://localhost:3000 ./scripts/demo-preflight.sh

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_URL="${API_URL:-http://127.0.0.1:8000}"
WEB_URL="${WEB_URL:-http://localhost:3000}"
ENV_FILE="$ROOT/backend/.env"

ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$1"; }
section() { printf '\n\033[1m%s\033[0m\n' "$1"; }

section "1. API and database"
if curl -fsS -m 3 "$API_URL/health" >/dev/null 2>&1; then
  ok "API reachable at $API_URL"
else
  bad "API unreachable at $API_URL — start: cd backend && .venv/bin/uvicorn app.main:app --port 8000"
fi

if curl -fsS -m 3 "$API_URL/health/ready" 2>/dev/null | grep -q '"ready"'; then
  ok "Database connected"
else
  warn "Database not ready — classroom flows need it (the standalone /lab page still computes locally)"
fi

section "2. Web routes"
for path in / /labzones /labzones/physics /labzones/physics/pendulum /labzones/physics/vernier /labzones/chemistry/calorimetry /labzones/mathematics/bisection /join /login /teacher/dashboard /teacher/reviews /school/equipment /hub; do
  code="$(curl -s -m 5 -o /dev/null -w '%{http_code}' "$WEB_URL$path" 2>/dev/null || echo 000)"
  case "$code" in
    200|307|308) ok "$path ($code)" ;;
    *)           bad "$path ($code)" ;;
  esac
done

section "3. Scientific engine (live numbers)"
DEMO="$(curl -fsS -m 5 "$API_URL/api/v1/pendulum/demo" 2>/dev/null || true)"
if [ -n "$DEMO" ]; then
  python3 - "$DEMO" <<'PY'
import json, sys
d = json.loads(sys.argv[1])
t = d["theory"]["period_s"]
s = d["simulation"]["period_s"]
m = d["experiment"]["average_period_s"]
err = d["comparison"]["comparisons"]["experiment"]["percentage_error_percent"]
print(f"  ✓ theory {t:.4f} s | simulation {s:.4f} s | measured {m:.4f} s | error {err:.3f}%")
PY
else
  bad "Pendulum demo endpoint failed"
fi

section "4. Teacher demo state"
if [ -f "$ENV_FILE" ]; then
  TOKEN="$(grep -E '^DEV_AUTH_TOKEN=' "$ENV_FILE" | head -1 | cut -d= -f2-)"
else
  TOKEN=""
fi

if [ -n "$TOKEN" ] && [ "$TOKEN" != "''" ]; then
  OVERVIEW="$(curl -fsS -m 5 -H "Authorization: Bearer $TOKEN" "$API_URL/api/v1/teacher/overview" 2>/dev/null || true)"
  if [ -n "$OVERVIEW" ]; then
    python3 - "$OVERVIEW" <<'PY'
import json, sys
d = json.loads(sys.argv[1])
print(f"  ✓ teacher: {d.get('teacher_name')} | active investigations: {d.get('active_investigations')} | groups: {d.get('total_groups')} | pending reviews: {d.get('pending_reviews')}")
for item in d.get("recent_investigations", []):
    print(f"    - {item['title']} · {item['status']} · {item['group_count']} groups · {item['completion_percent']}% complete · {item['access_mode']}")
if d.get("pending_reviews", 0) == 0:
    print("  ! Review queue is empty. Either submit during the live demo (ideal) or pre-run one submission in prep.")
else:
    print("  ✓ Review queue has at least one submission.")
PY
  else
    warn "Could not read teacher overview (dev token rejected or DB unavailable)"
  fi
else
  warn "No DEV_AUTH_TOKEN in backend/.env — sign in with the demo teacher account instead"
fi

section "5. Demo assets"
GLB_COUNT="$(find "$ROOT/frontend/public/models/cozy-science-lab" -name '*.glb' 2>/dev/null | wc -l | tr -d ' ')"
ok "$GLB_COUNT 3D assets in cozy-science-lab"

section "6. Before you walk on stage"
cat <<'EOF'
  [ ] Regenerate session codes (the old ones are hashed, not recoverable)
  [ ] Keep the one-time code panel open
  [ ] Have one submitted attempt in the review queue
  [ ] Pre-create a shared-device session with 2 groups (optional demo)
  [ ] Pre-authenticate the school equipment tab (optional demo)
  [ ] Open /docs in a background tab
  [ ] Screen recording fallback ready
  [ ] Phone hotspot ready
  [ ] Say the numbers once: 2.0061 · 2.0147 · 2.0067
EOF

printf '\n\033[1mReady check complete.\033[0m\n'
