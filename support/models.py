"""Database models for AI support conversations, chat messages, and agent logs."""

from django.db import models
from django.contrib.auth.models import User
from orders.models import Order



class Conversation(models.Model):
    """Links a customer and an order to a single support chat thread."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="conversations")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="conversations")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return a readable summary identifying the user and order."""
        return f"Conversation #{self.id} - {self.user.username} / Order #{self.order.id}"
    
    @property
    def manager_involved(self):
        """Return True if the Manager Agent has logged any activity on this conversation."""
        return self.agentlogs.filter(event_type="manager").exists()
    
    @property
    def risk_assessed(self):
        """Return True if the Risk Agent has logged a fraud assessment on this conversation."""
        return self.agentlogs.filter(event_type="risk").exists()

    

class Message(models.Model):
    """Stores an individual chat message exchanged between customer and AI assistant."""

    ROLE_CHOICES = [
        ("user", "User"),
        ("assistant", "Assistant"),
    ]
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the role and the first 50 characters of the message."""
        return f"{self.role}: {self.content[:50]}" # Agent: We are checking your request, please wait...
    

class AgentLog(models.Model):
    """Audit log entry recording each step taken by agents during a conversation."""

    # Categories of events emitted to both the DB and the live SSE dashboard.
    EVENT_CHOICES = [
        ("support", "Support Agent"),
        ("tool_call", "Tool Call"),
        ("tool_result", "Tool Result"),
        ("manager", "Manager Agent"),
        ("risk", "Risk Agent"),
        ("final", "Final Reply"),
    ]
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="agentlogs")
    event_type = models.CharField(max_length=20, choices=EVENT_CHOICES)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the event type tag and a short preview of the log message."""
        return f"[{self.event_type}] - {self.message[:40]}"
