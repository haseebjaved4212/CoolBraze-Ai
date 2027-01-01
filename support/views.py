"""Views for the AI support chat endpoint and staff monitoring dashboard."""

from django.shortcuts import render, get_object_or_404
import json
from django.http import JsonResponse, StreamingHttpResponse
import time

from .agents import run_support_agent
from .event_queue import publish, subscribe, unsubscribe
from .models import Conversation, Message

from orders.models import Order
from django.contrib.admin.views.decorators import staff_member_required



def chat(request, order_id):
    """Handle a customer chat message POST and return the AI agent's reply.

    Loads or creates a ``Conversation`` for the authenticated user and order,
    saves the user message, publishes it to the live SSE stream, runs Maya
    (``run_support_agent``), persists the assistant reply, and responds with JSON.

    Args:
        request: Incoming HTTP POST request containing JSON ``{"message": ...}``.
        order_id: Primary key of the customer's ``Order``.

    Returns:
        JsonResponse: ``{"reply": <assistant text>}`` on success, or HTTP 400
        if the message payload is empty.
    """
    if request.method == 'POST':
        data = json.loads(request.body)
        user_message = data.get("message")

        if not user_message:
            return JsonResponse({"error": "Empty message"}, status=400)
        
        order = get_object_or_404(Order, id=order_id, user=request.user)

        conversation, created = Conversation.objects.get_or_create(user=request.user, order=order)

        Message.objects.create(conversation=conversation, role="user", content=user_message)

        # Push the incoming user message to any open dashboard SSE streams.
        event = {"type": "user_message", "message": user_message, "name": request.user.first_name}
        publish(conversation.id, event)

        # Send user message and conversation context to the support agent loop.
        reply = run_support_agent(user_message, conversation.id, order.id, request.user.id)
        # Store the assistant's final reply.
        Message.objects.create(conversation=conversation, role="assistant", content=reply)
        
        # time.sleep(5)
        return JsonResponse({"reply": reply})
    

@staff_member_required
def dashboard(request):
    """Render the staff monitoring dashboard listing all conversations, newest first.

    Args:
        request: Incoming HTTP request from a staff member.

    Returns:
        HttpResponse rendering ``support/dashboard.html``.
    """
    conversations = Conversation.objects.all().order_by("-created_at")
    print('conversations===>', conversations)
    context = {
        'conversations': conversations,
    }
    return render(request, "support/dashboard.html", context)


@staff_member_required
def conversation_detail(request, conversation_id):
    """Render chat history and persisted agent logs for a single conversation.

    Args:
        request: Incoming HTTP request from a staff member.
        conversation_id: Primary key of the ``Conversation`` to inspect.

    Returns:
        HttpResponse rendering ``support/conversation_detail.html``, or HTTP 404.
    """
    conversation = get_object_or_404(Conversation, id=conversation_id)
    messages = conversation.messages.order_by("created_at")
    agentlogs = conversation.agentlogs.order_by("created_at")

    context = {
        "conversation": conversation,
        "messages": messages,
        "agentlogs": agentlogs
    }
    return render(request, "support/conversation_detail.html", context)


# @staff_member_required
def conversation_stream(request, conversation_id):
    """Stream live agent events for a conversation over Server-Sent Events (SSE).

    Subscribes an in-memory queue via ``event_queue.subscribe()``, yields each
    event as an SSE ``data:`` frame, and unsubscribes on disconnect.

    Args:
        request: Incoming HTTP request from the dashboard client.
        conversation_id: Primary key of the ``Conversation`` to stream.

    Returns:
        StreamingHttpResponse with ``text/event-stream`` content type and
        anti-buffering headers.
    """
    def event_stream(conversation_id):
        q = subscribe(conversation_id)

        try:
            while True:
                event = q.get() # wait for the next event

                yield f"data: {json.dumps(event)}\n\n"
        finally:
            unsubscribe(conversation_id, q)
    response = StreamingHttpResponse(event_stream(conversation_id), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
