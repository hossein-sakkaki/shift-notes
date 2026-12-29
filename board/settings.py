import os
import secrets

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or secrets.token_urlsafe(48)
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "10.0.2.2", "testserver"]
USE_TZ = True
INSTALLED_APPS = ["django.contrib.contenttypes", "rest_framework", "board"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("DB_PATH", "notes.db"),
        "OPTIONS": {"timeout": 10},
    }
}
ROOT_URLCONF = "board.api"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
REST_FRAMEWORK = {
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}
broker = os.getenv("REDIS_URL")
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [broker]},
    }
    if broker
    else {"BACKEND": "channels.layers.InMemoryChannelLayer"}
}
CELERY_BROKER_URL = broker or "memory://"
CELERY_TASK_ALWAYS_EAGER = not broker
CELERY_TASK_IGNORE_RESULT = True
