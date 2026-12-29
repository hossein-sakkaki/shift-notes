from django.db import models


class Note(models.Model):
    token = models.UUIDField(unique=True)
    body = models.CharField(max_length=300)
    preview = models.CharField(max_length=64, blank=True)
    created = models.DateTimeField(auto_now_add=True)
