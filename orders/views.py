"""Views for displaying a customer's orders, refund history, and support chat."""

from django.shortcuts import render, get_object_or_404
from .models import Order, RefundRequest
from django.contrib.auth.decorators import login_required
from support.models import Conversation


@login_required
def orders_list(request):
    """Render the list of orders belonging to the currently authenticated user.

    Args:
        request: The incoming HTTP request.

    Returns:
        HttpResponse rendering ``orders_list.html`` with the user's orders.
    """
    orders = Order.objects.filter(user=request.user)
    context = {
        'orders': orders,
    }
    return render(request, 'orders_list.html', context)


def order_detail(request, order_id):
    """Render details for a single order owned by the requesting user.

    Includes any refund requests linked to the order and, if a support
    conversation exists for it, the ordered chat message history.

    Args:
        request: The incoming HTTP request.
        order_id: Primary key of the ``Order`` to retrieve.

    Returns:
        HttpResponse rendering ``order_detail.html`` with order context, or
        HTTP 404 if the order does not exist or belongs to another user.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Get refund history for this order.
    refunds = RefundRequest.objects.filter(order=order)

    # Load existing support conversation and messages chronologically, if any.
    try:
        conversation = Conversation.objects.get(user=request.user, order=order)
        previous_messages = conversation.messages.order_by("created_at")
    except Conversation.DoesNotExist:
        conversation = None
        previous_messages = []

    context = {
        'order': order,
        'refunds': refunds,
        "conversation": conversation,
        "previous_messages": previous_messages,
    }
    return render(request, "order_detail.html", context)
