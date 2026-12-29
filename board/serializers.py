from rest_framework import serializers

from .models import Note


class NewNote(serializers.Serializer):
    token = serializers.UUIDField()
    body = serializers.CharField(max_length=300)


class FeedNote(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = ("id", "body", "preview", "created")
