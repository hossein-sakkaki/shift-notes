import os

from asgiref.sync import async_to_sync
from celery import Celery
from channels.layers import get_channel_layer

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "board.settings")
app = Celery("board")
app.config_from_object("django.conf:settings", namespace="CELERY")


@app.task
def prepare_preview(note_id):
    from .models import Note

    note = Note.objects.get(pk=note_id)
    line = " ".join(note.body.split())
    preview = line if len(line) <= 64 else line[:63] + "…"
    Note.objects.filter(pk=note_id).update(preview=preview)
    async_to_sync(get_channel_layer().group_send)(
        "board", {"type": "board.changed", "id": note_id}
    )
