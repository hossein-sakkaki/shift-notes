#!/usr/bin/env bash
set -euo pipefail
source ci/serve.sh
cd ios
xcodegen generate
xcodebuild -version
device=$(xcrun simctl list devices available -j | python3 -c '
import json, sys
groups = json.load(sys.stdin)["devices"]
print(next(d["udid"] for key in sorted(groups, reverse=True) if ".iOS-" in key
           for d in groups[key] if d["name"].startswith("iPhone")))
')
xcrun simctl bootstatus "$device" -b
xcodebuild -project ShiftNotes.xcodeproj -scheme ShiftNotes \
  -destination "platform=iOS Simulator,id=$device" \
  -parallel-testing-enabled NO -derivedDataPath "$tmp/build" \
  test
