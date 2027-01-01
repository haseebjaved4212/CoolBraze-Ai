"""ASGI configuration for the dj_ai_employee_main project.

Exposes the ASGI callable as a module-level variable named ``application``
for deployment on ASGI-compatible servers (e.g., Uvicorn, Daphne, Hypercorn).

For more information on this file, see:
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

# Ensure the project settings module is set before loading the application.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dj_ai_employee_main.settings')

# ASGI application callable used by the server to handle incoming requests.
application = get_asgi_application()

