"""ASGI config for Empire of Nations Django Admin."""
import os
from django.core.asgi import get_asgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
application = get_asgi_application()
