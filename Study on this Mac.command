#!/bin/bash
#
#  Double-click this file to study. Everything stays on this Mac.
#
#  WHY A LOCAL SERVER RATHER THAN JUST OPENING index.html
#  Two reasons, and the second is the one that matters:
#
#   1. The page loads verbs.json and words.json with fetch(), which a file:// page is not
#      allowed to do. Opened directly, the verb sheet and the word list are both empty.
#
#   2. localStorage on file:// is treated inconsistently between Safari and Chrome, and all
#      file:// pages may share one bucket. Your entire practice record -- every box, every
#      due date, months of it -- lives in localStorage. http://localhost is an ordinary
#      origin: fetch works and storage persists, per-browser, reliably.
#
#  It binds to 127.0.0.1 only, so nothing on the network can reach it. No files leave the
#  machine, there is no account, and nothing is uploaded.
#
#  To stop: close this window, or press Ctrl-C.

cd "$(dirname "$0")" || exit 1

if [ ! -f index.html ]; then
  echo "Can't find index.html next to this script. Keep them in the same folder."
  read -r -p "Press Return to close. " _; exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 isn't installed. Install Xcode Command Line Tools with:  xcode-select --install"
  read -r -p "Press Return to close. " _; exit 1
fi

PORT=8777
while lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; do
  PORT=$((PORT + 1))
  [ "$PORT" -gt 8800 ] && { echo "No free port in 8777-8800."; read -r -p "Press Return. " _; exit 1; }
done

python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT INT TERM

# Wait for it to actually accept a connection rather than guessing with sleep.
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -s -o /dev/null "http://127.0.0.1:$PORT/index.html"; then break; fi
  sleep 0.3
done

echo
echo "  Spanish in the Present"
echo "  http://localhost:$PORT/"
echo
echo "  Serving $(pwd)"
echo "  Leave this window open while you study. Close it, or press Ctrl-C, when you're done."
echo

open "http://localhost:$PORT/"
wait $SRV
