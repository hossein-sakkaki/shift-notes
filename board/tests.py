from uuid import uuid4

from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase

from .asgi import application
from .models import Note
from .tasks import prepare_preview


class BoardTests(TransactionTestCase):
    def setUp(self):
        self.token = str(uuid4())

    def submit(self, body):
        return self.client.post(
            "/notes/", {"body": body, "token": self.token}, content_type="application/json"
        )

    def test_lost_response(self):
        a = self.submit("Check loading bay")
        b = self.submit("Check loading bay")
        self.assertEqual([a.status_code, b.status_code], [201, 200])
        self.assertEqual(a.json()["id"], b.json()["id"])
        self.assertEqual(Note.objects.count(), 1)

    def test_conflict(self):
        self.submit("Original")
        self.assertEqual(self.submit("Changed").status_code, 409)
        self.assertEqual(Note.objects.get().body, "Original")

    def test_validation(self):
        for body in ["   ", "x" * 301]:
            self.assertEqual(self.submit(body).status_code, 400)
        self.assertFalse(Note.objects.exists())

    def test_preview_is_repeatable(self):
        row = self.submit("x" * 75).json()
        prepare_preview(row["id"])
        data = self.client.get("/notes/").json()[0]
        self.assertEqual(data["preview"], "x" * 63 + "…")
        self.assertNotIn("token", data)

    def test_recent_first_and_bounded(self):
        Note.objects.bulk_create([Note(token=uuid4(), body=str(i)) for i in range(55)])
        rows = self.client.get("/notes/").json()
        self.assertEqual([len(rows), rows[0]["body"], rows[-1]["body"]], [50, "54", "5"])

    async def test_websocket_sync_and_update(self):
        ws = WebsocketCommunicator(
            application, "/updates/", headers=[(b"origin", b"http://localhost")]
        )
        self.assertTrue((await ws.connect())[0])
        self.assertEqual(await ws.receive_json_from(), {"event": "sync"})
        await get_channel_layer().group_send("board", {"type": "board.changed", "id": 8})
        self.assertEqual(await ws.receive_json_from(), {"event": "refresh", "id": 8})
        await ws.disconnect()

    async def test_unrelated_origin(self):
        ws = WebsocketCommunicator(
            application, "/updates/", headers=[(b"origin", b"https://unrelated.example")]
        )
        self.assertFalse((await ws.connect())[0])
        await ws.disconnect()


class DeliveryTests(TransactionTestCase):
    def test_bad_id_does_not_insert(self):
        response = self.client.post(
            "/notes/", {"token": "bad", "body": "Friday"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Note.objects.exists())

    def test_form_post_is_not_an_api_submission(self):
        response = self.client.post("/notes/", {"token": str(uuid4()), "body": "Friday"})
        self.assertEqual(response.status_code, 415)
        self.assertFalse(Note.objects.exists())

    def test_worker_waits_for_commit_and_skips_rollbacks(self):
        from unittest.mock import patch

        from django.db import transaction

        from .services import submit_note

        with patch("board.services.prepare_preview.delay") as enqueue:
            with transaction.atomic():
                submit_note(request_id=uuid4(), body="Discard me")
                transaction.set_rollback(True)
            enqueue.assert_not_called()
            with transaction.atomic():
                result = submit_note(request_id=uuid4(), body="Deliver me")
                enqueue.assert_not_called()
            enqueue.assert_called_once_with(result.note.pk)
        self.assertEqual(Note.objects.count(), 1)

    def test_retry_after_broker_outage(self):
        from unittest.mock import patch

        from .services import submit_note

        payload = {"request_id": uuid4(), "body": "Shift starts at nine"}
        with (
            patch("board.services.prepare_preview.delay", side_effect=ConnectionError),
            self.assertRaises(ConnectionError),
        ):
            submit_note(**payload)
        self.assertEqual(Note.objects.get().preview, "")
        self.assertFalse(submit_note(**payload).created)
        self.assertEqual(Note.objects.get().preview, payload["body"])

    def test_completed_note_is_not_requeued(self):
        from unittest.mock import patch

        from .services import submit_note

        payload = {"request_id": uuid4(), "body": "One update"}
        submit_note(**payload)
        with patch("board.services.prepare_preview.delay") as enqueue:
            result = submit_note(**payload)
            self.assertFalse(result.created)
            enqueue.assert_not_called()
