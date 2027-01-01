"""Django admin configuration for the support app.

Registers ``Conversation``, ``Message``, and ``AgentLog`` with the default
Django admin interface for inspection and debugging.
"""

from django.contrib import admin
from .models import Conversation, Message, AgentLog


# Register support models using Django's default ModelAdmin.
admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(AgentLog)
