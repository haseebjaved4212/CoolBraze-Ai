"""URL configuration for the support app.

Included under the ``/support/`` prefix by the project's root URLconf.
"""

from django.urls import path
from . import views


urlpatterns = [
    # POST endpoint sending a customer message to the AI support agent for an order.
    path('chat/<int:order_id>/', views.chat, name="chat"),
    # Staff monitoring dashboard listing all support conversations.
    path('dashboard/', views.dashboard, name="dashboard"),
    # Staff detail page showing chat messages and agent logs for one conversation.
    path('dashboard/<int:conversation_id>/', views.conversation_detail, name="conversation_detail"),

    # Server-Sent Events (SSE) stream pushing live agent events to the dashboard.
    path('dashboard/stream/<int:conversation_id>/', views.conversation_stream, name="conversation_stream"),
]

