"""In-memory pub/sub event queue for Server-Sent Events (SSE) streaming.

Connects live AI agent activity in ``agents.py`` and ``views.py`` to one or
more open staff dashboard browser tabs listening to a given conversation ID.
"""

import queue


# Maps conversation_id -> list of per-client Queue objects.
subscribers = {} # {5: [queue_1, queue_2], 24: [queue_3]}


def subscribe(conversation_id):
    """Register a new listener queue for a conversation.

    Args:
        conversation_id: Primary key of the ``Conversation`` to subscribe to.

    Returns:
        queue.Queue: Queue that receives published event dicts for this tab.
    """
    q = queue.Queue() # create an empty queue for this browser tab

    if conversation_id not in subscribers:
        subscribers[conversation_id] = []

    subscribers[conversation_id].append(q)
    return q


def unsubscribe(conversation_id, q):
    """Remove a listener queue when its SSE client disconnects.

    Args:
        conversation_id: Primary key of the ``Conversation``.
        q: The ``queue.Queue`` instance returned by ``subscribe()``.
    """
    if conversation_id in subscribers:
        subscribers[conversation_id].remove(q)
        # Clean up empty subscriber lists to avoid leaking dict keys.
        if not subscribers[conversation_id]:
            del subscribers[conversation_id]



def publish(conversation_id, event):
    """Broadcast an event dictionary to all queues subscribed to a conversation.

    Args:
        conversation_id: Primary key of the target ``Conversation``.
        event: JSON-serializable event dictionary (e.g., ``{"type": ..., "message": ...}``).
    """
    if conversation_id in subscribers:
        for q in subscribers[conversation_id]:
            q.put(event)


# Sentinel event signaling SSE consumers that the current agent turn has finished.
DONE = {"type": "done"}
