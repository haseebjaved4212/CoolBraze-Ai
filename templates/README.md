# Frontend Templates (`templates/`)

CoolBraze-AI uses server-rendered Django templates styled with Bootstrap 5.3.0 (via CDN) and inline CSS/JavaScript. There is no frontend build step or `package.json`.

## Directory Structure

```text
templates/
├── index.html                          # Empty placeholder file
├── login.html                          # Customer and staff login page
├── order_detail.html                   # Order metadata, refund history, and interactive AI chat widget
├── orders_list.html                    # Authenticated customer's order list
└── support/
    ├── conversation_detail.html        # Two-column live transcript + SSE agent activity monitor
    ├── dashboard.html                  # Staff table of all conversations and escalation flags
    └── dashboard_base.html             # Base layout with fixed dark sidebar for staff pages
```

## Template-to-View and API Mapping

| Template | Rendered By | Route | Outbound Requests / Streams |
| :--- | :--- | :--- | :--- |
| `login.html` | `django.contrib.auth.views.LoginView` | `/login/` | `POST /login/` |
| `orders_list.html` | `orders.views.orders_list` | `/orders/` | Links to `/orders/<id>/` and `POST /logout/` |
| `order_detail.html` | `orders.views.order_detail` | `/orders/<order_id>/` | `POST /support/chat/<order_id>/` (JSON with `X-CSRFToken`) |
| `support/dashboard.html` | `support.views.dashboard` | `/support/dashboard/` | Links to `/support/dashboard/<conversation_id>/` |
| `support/conversation_detail.html` | `support.views.conversation_detail` | `/support/dashboard/<conversation_id>/` | `EventSource('/support/dashboard/stream/<conversation_id>/')` |

## Interactive Flows

### 1. Customer Chat Widget (`templates/order_detail.html`)
- Displays order metadata, status badge, and any prior `RefundRequest` entries on the left (`col-md-8`), with a collapsible support card and chat box on the right (`col-md-4`).
- Preloads prior `Conversation` messages passed as `previous_messages` from `orders.views.order_detail`.
- `sendMessage()` appends the customer bubble immediately, disables the input, schedules a temporary `Typing...` indicator (`showTyping()`), sends a `fetch()` POST request to `/support/chat/{{ order.id }}/` with `{"message": message}` and the CSRF token, and renders `data.reply` upon completion.

### 2. Live Staff Monitoring Dashboard (`templates/support/conversation_detail.html`)
- Extends `support/dashboard_base.html`.
- Renders historical `messages` (left column: `#chat-transcript`) and persisted `agentlogs` (right column: `#agent-activity`) on initial page load.
- Opens an SSE stream via `new EventSource('/support/dashboard/stream/' + conversationId + '/')` and routes incoming JSON events by `event.type`:
  - `user_message`: Appends the customer message to `#chat-transcript` and shows a spinner in `#agent-activity`.
  - `tool_call`, `tool_result`, `manager`, `risk`: Appends a color-coded badge entry to `#agent-activity` (`bg-primary`, `bg-secondary`, `bg-warning text-dark`, `bg-danger`) and keeps the spinner active.
  - `final`: Appends the final log entry to `#agent-activity` (`bg-success`) and appends Maya's reply bubble to `#chat-transcript`.
  - `done`: Removes the spinner (`hideSpinner()`).

## Visual Design Tokens (Inline CSS)

| Token | Hex Value | Usage |
| :--- | :--- | :--- |
| Deep Navy | `#1a1a2e` | Navbar, sidebar, primary buttons, headings, customer chat bubbles |
| Hover Navy | `#2d2d4e` | Primary button hover state |
| Ice-Blue Gray | `#f0f4f8` | Page background (`login.html`, `order_detail.html`) |
| AI Violet Accent | `#6c5ce7` | Input focus border highlight |
| Maya Bubble Surface | `#ede9fe` | Soft lavender background for Maya messages in staff transcript |
| Maya Bubble Text | `#3C3489` | Deep indigo text inside Maya messages |
| Live Status Dot | `#1D9E75` | Emerald indicator in the `Agent Activity` panel header |
