"""WSGI configuration for the dj_ai_employee_main project.

Exposes the WSGI callable as a module-level variable named ``application``
for deployment on WSGI-compatible servers (e.g., Gunicorn, uWSGI).

For more information on this file, see:
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

# Ensure the project settings module is set before loading the application.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dj_ai_employee_main.settings')

# WSGI application callable used by the server to handle incoming requests.
application = get_wsgi_application()

