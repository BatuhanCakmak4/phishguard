#!/bin/bash
# Opens the built app the way a double-click does and checks that it answers.
set -euo pipefail
app="$1"
url="http://127.0.0.1:8000"
trap 'cat ~/Library/Logs/PhishGuard/phishguard.log || true' EXIT

codesign --verify --deep --strict "$app"
open "$app"
for _ in $(seq 60); do curl -fs "$url/api/health" && break; sleep 1; done
curl -fs "$url/api/health" | grep -q '"model_loaded":true'
curl -fs "$url/" | grep -q PhishGuard
curl -fs "$url/api/model" > /dev/null
curl -fs -X POST "$url/api/analyze" -H 'Content-Type: application/json' -d '{
  "subject": "Verify your account",
  "body": "Your account has been suspended. Click here now: http://paypal.com.secure-login.xyz/verify"
}' | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r["score"], r["category"]); assert r["category"] == "Phishing"'
test -f ~/Library/Application\ Support/PhishGuard/phishguard.db

# A second double-click must not start a second copy.
open "$app"; sleep 2
test "$(pgrep -x PhishGuard | wc -l)" -eq 1
sleep 5
screencapture -x "${2:-screen.png}" || true

pkill -x PhishGuard
for _ in $(seq 10); do pgrep -x PhishGuard > /dev/null || break; sleep 1; done
if curl -fs "$url/api/health"; then echo "still running"; exit 1; fi

# When another program holds the port, the app shows a message and does not serve.
python3 -m http.server 8000 --bind 127.0.0.1 > /dev/null 2>&1 & other=$!
sleep 1; open "$app"; sleep 8
grep -q "used by another program" ~/Library/Logs/PhishGuard/phishguard.log
screencapture -x "${2:-screen.png}.port.png" || true
kill $other; pkill -x PhishGuard || true
echo "Smoke test passed"
