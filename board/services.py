"""Rules for a single shared, synthetic handoff board."""

from dataclasses import dataclass
from functools import partial
from uuid import UUID

from django.db import transaction

from .models import Note
from .tasks import prepare_preview


class NoteConflict(Exception):
    """The client reused a previous submission ID for different content."""


@dataclass(frozen=True)
class Submission:
    note: Note
    created: bool


@transaction.atomic
def submit_note(*, request_id: UUID, body: str) -> Submission:
    # The unique database constraint is the tie-breaker for overlapping retries.
    note, created = Note.objects.get_or_create(token=request_id, defaults={"body": body})
    if note.body != body:
        raise NoteConflict
    if not note.preview:
        # The worker must never see an uncommitted row. A replay can also
        # recover a note committed while the broker was offline.
        transaction.on_commit(partial(prepare_preview.delay, note.pk))
    return Submission(note, created)
