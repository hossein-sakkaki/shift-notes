# Shift Notes

[![Verify Shift Notes](https://github.com/hossein-sakkaki/shift-notes/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/hossein-sakkaki/shift-notes/actions/workflows/verify.yml)

A shift ends, someone leaves a note, and Wi-Fi drops before the server replies. Can they press the button again without leaving two notes?

The most useful place to start is [the browser test](tests/reload.py). It waits for Django to save the note, drops the reply, then reloads the tab. Pressing **Retry** sends the original ID. The next person sees one handoff.

This is an independent, AI-assisted portfolio example built with fictional data. Run it locally with sample notes only. Everyone who can reach the server can read and write to the same board.

| Example | Start reading here | What to try |
| --- | --- | --- |
| Django REST API | [Write service](board/services.py) and [tests](board/tests.py) | Repeat a POST with the same UUID, then try a changed body. |
| Live handoff board | [WebSockets](board/asgi.py), [worker](board/tasks.py) and [pending note](board/outbox.mjs) | Open two tabs and leave a note. The other tab refreshes without a reload. |
| Native readers | [SwiftUI](ios/NotesModel.swift) and [Kotlin / Compose](android/app/src/main/java/demo/notes/BoardViewModel.kt) | Fetch the latest handoffs in a simulator, then stop the server and refresh again. |

## Run locally

Use Python 3.12 in a fresh virtual environment. Without REDIS_URL the worker runs inline and Channels uses memory, so run a single server process.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python manage.py migrate
python manage.py test
python -m daphne -b 127.0.0.1 -p 8000 board.asgi:application
```

Open [localhost](http://127.0.0.1:8000/) twice. In a second terminal run `.venv/bin/python smoke.py` against a quiet local instance. It writes one sample note.

For a separate worker, stop the first server and run `docker compose up --build`. The API and worker use a shared SQLite volume and Redis. Run the same smoke test from the host. Stop the stack with `docker compose down`. The named volume preserves notes.

## Why a retry works

Before the first POST, the [web client](board/index.html) saves one pending note and a UUID in sessionStorage. A reload in the same tab restores the text. The person at the keyboard decides whether to retry or discard it. Discarding a local copy never deletes a saved handoff.

The [API](board/api.py) trims whitespace and accepts 1–300 characters. The [database](board/models.py) enforces a unique UUID per note.

| Request | Response | Result |
| --- | --- | --- |
| New ID | 201 | A new note appears. |
| Same ID and same trimmed text | 200 | The caller gets the existing note. |
| Same ID with changed text | 409 | The original note stays intact. |
| New ID with identical text | 201 | A later shift can leave the same message intentionally. |

A task is queued after commit. It prepares a short preview and sends a refresh event. The event carries an ID, so clients fetch canonical data from GET /notes/ on connection and on updates. The feed returns the latest 50 notes. A preview can be empty until processing completes.

## Native readers

- **iOS** — On a Mac with Xcode and XcodeGen, run `cd ios && xcodegen generate && open ShiftNotes.xcodeproj`. Choose an iOS 16+ simulator. Pull to refresh.
- **Android** — Use JDK 17, SDK 35 and Gradle 8.9. From android/ run `gradle :app:assembleDebug` or import that directory in Android Studio. Run in a standard Android emulator. Refresh fetches data via 10.0.2.2, the emulator's host alias.
- Both readers keep the previous list visible when a refresh fails. WebSocket updates are demonstrated by the web client only.

## Reproduce the failure

Run the following in another terminal with the virtual environment active and the server running. The first command uses Node 20+ and needs no npm packages. The browser test writes one fictional handoff.

```sh
node --test tests/outbox.test.mjs
python -m pip install playwright
python -m playwright install chromium
python tests/reload.py
```

The Django suite also covers a broker outage between committing the row and scheduling its preview. Retrying that request schedules the missing work. The [two-listener check](smoke.py) exercises the WebSocket path through to a saved preview.

## Check the whole project

The [build workflow](.github/workflows/verify.yml) runs three independent checks. The mobile checks start a local Django API with a temporary database. Both readers look for the same handoff, “Leave the key at reception.”

| Check | What it verifies | Run from the project root |
| --- | --- | --- |
| Docker Compose | Builds the API and worker, starts Redis, checks two WebSockets and a browser retry, then compares the feed before and after an API restart. | `bash ci/docker.sh` |
| iOS | Builds the app in Xcode and runs [XCTest](ios/Tests/NotesModelTests.swift) on an iPhone simulator. Tests cover a live HTTP request, recovery after a timeout and the [handoff visible on launch](ios/UITests/HandoffUITests.swift). | `bash ci/ios.sh` |
| Android | Builds the debug APK, runs [ViewModel tests](android/app/src/test/java/demo/notes/BoardViewModelTest.kt) and checks the rendered text on an emulator. | `gradle -p android :app:assembleDebug :app:testDebugUnitTest` then `bash ci/android.sh` |

Start with port 8000 free. Use Python 3.12 and the native tools listed above. The Docker check also needs Docker Compose v2, Node 20+ and Chromium system libraries. It removes only the temporary Compose project it creates. The Android check needs one running emulator with ADB available. It installs the debug APK on that emulator. Run the iOS check on macOS with an installed iPhone simulator runtime.

## Limits

Closing the tab can lose the pending draft. A worker crash may leave a preview unfinished, and concurrent writers can hit SQLite locking. The unique ID protects the saved row, while workers may run more than once. For a shared service, the next steps would be team-level access controls, scoped request IDs and a durable job queue with reconciliation.
