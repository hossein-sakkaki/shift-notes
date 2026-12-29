from pathlib import Path

from django.http import FileResponse
from django.urls import path
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import JSONParser
from rest_framework.response import Response

from .models import Note
from .serializers import FeedNote, NewNote
from .services import NoteConflict, submit_note

FEED_SIZE = 50


@api_view(["GET", "POST"])
@parser_classes([JSONParser])
def notes(request):
    if request.method == "GET":
        latest = Note.objects.order_by("-pk")[:FEED_SIZE]
        return Response(FeedNote(latest, many=True).data)

    data = NewNote(data=request.data)
    data.is_valid(raise_exception=True)
    try:
        result = submit_note(
            request_id=data.validated_data["token"],
            body=data.validated_data["body"],
        )
    except NoteConflict:
        return Response(
            {"code": "note_conflict", "detail": "This ID already belongs to another note."},
            status=status.HTTP_409_CONFLICT,
        )

    code = status.HTTP_201_CREATED if result.created else status.HTTP_200_OK
    return Response(FeedNote(result.note).data, status=code)


def index(request):
    return FileResponse(Path(__file__).with_name("index.html").open("rb"))


def outbox_script(request):
    return FileResponse(
        Path(__file__).with_name("outbox.mjs").open("rb"), content_type="text/javascript"
    )


urlpatterns = [
    path("", index),
    path("notes/", notes),
    path("outbox.mjs", outbox_script),
]
