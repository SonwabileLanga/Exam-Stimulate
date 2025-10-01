"""
ASGI config for exam_simulator project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_simulator.settings')

application = get_asgi_application()
