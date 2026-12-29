#!/usr/bin/env bash
set -euo pipefail
source ci/serve.sh
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
adb shell am start -W -n demo.notes/.MainActivity
for attempt in {1..12}; do
  adb shell uiautomator dump /data/local/tmp/shift-notes-check.xml >/dev/null || continue
  adb exec-out cat /data/local/tmp/shift-notes-check.xml > "$tmp/board.xml"
  if grep -Fq 'Leave the key at reception.' "$tmp/board.xml"; then
    echo 'PASS: Android rendered the Django handoff'
    exit 0
  fi
  sleep 1
done
adb logcat -d -t 120 AndroidRuntime:E '*:S'
cat "$tmp/board.xml"
exit 1
