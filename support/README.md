# Support App (`support/`)

The `support` app is the core engine of CoolBraze-AI. 
It implements the three-agent Claude orchestration loop, tool execution layer, ChromaDB RAG pipeline, mock shipment tracking, persisted audit logs, and real-time SSE streaming for the staff dashboard.

## Directory Structure

```text
support/
├── documents/
│   ├── product_faq.pdf        # Product FAQ indexed into ChromaDB
│   ├── refund_policy.pdf      # Refund eligibility rules indexed into ChromaDB
│   └── warranty_policy.pdf    # Warranty terms indexed into ChromaDB
├── migrations/
├── __init__.py
├── admin.py                   # Registers Conversation, Message, AgentLog
├── agents.py                  # Maya, Manager, and Risk agent loops + tool schemas
├── apps.py                    # AppConfig registration
├── event_queue.py             # In-memory pub/sub queue for live SSE events
├── models.py                  # Conversation, Message, and AgentLog ORM models
├── rag.py                     # PDF extraction, chunking, and ChromaDB retrieval
├── tests.py                   # Unit tests placeholder
├── tools.py                   # Python implementations of Claude agent tools
├── tracking_data.py           # Mock carrier tracking dataset (DELIVERY_DATA)
├── urls.py                    # Routes mounted under /support/
└── views.py                   # Chat POST endpoint, staff dashboard, and SSE stream
```

## Data Models (`support/models.py`)

- **`Conversation`:** Links a `User` and an `orders.Order` to a support thread. Exposes two computed properties used in `templates/support/dashboard.html`:
  - `manager_involved`: `True` if any related `AgentLog` has `event_type="manager"`.
  - `risk_assessed`: `True` if any related `AgentLog` has `event_type="risk"`.
- **`Message`:** Stores each chat turn (`role`: `user` or `assistant`, `content`, `created_at`) ordered chronologically for both the UI and the Claude message history.
- **`AgentLog`:** Persists every auditable agent step with `event_type` choices: `support`, `tool_call`, `tool_result`, `manager`, `risk`, and `final`.

## URL Endpoints and Views (`support/urls.py` and `support/views.py`)

| Route | View | Auth / Access | Behavior |
| :--- | :--- | :--- | :--- |
| `POST /support/chat/<int:order_id>/` | `views.chat` | Authenticated owner of order | Parses JSON `{"message": ...}`, loads/creates `Conversation`, saves user `Message`, publishes `user_message` event to SSE, calls `run_support_agent()`, saves assistant `Message`, returns `{"reply": ...}` |
| `GET /support/dashboard/` | `views.dashboard` | `@staff_member_required` | Lists all `Conversation` rows newest-first in `templates/support/dashboard.html` |
| `GET /support/dashboard/<int:conversation_id>/` | `views.conversation_detail` | `@staff_member_required` | Loads chronological `messages` and `agentlogs` into `templates/support/conversation_detail.html` |
| `GET /support/dashboard/stream/<int:conversation_id>/` | `views.conversation_stream` | Open SSE stream | Subscribes to `event_queue.subscribe(conversation_id)` and streams `data: <json>\n\n` frames with `Cache-Control: no-cache` and `X-Accel-Buffering: no`; unsubscribes in `finally` |

## Multi-Agent Orchestration (`support/agents.py`)

All three agents use the Anthropic Messages API (`client.messages.create` with `max_tokens=1024`, configured via `settings.ANTHROPIC_API_KEY` and `settings.ANTHROPIC_MODEL`) inside a `while True` tool-use loop that runs until `response.stop_reason != 'tool_use'`.

```mermaid
sequenceDiagram
    participant View as support/views.py (chat)
    participant Maya as run_support_agent (Maya)
    participant Tools as support/tools.py
    participant RAG as support/rag.py
    participant Mgr as run_manager_agent (Manager)
    participant Risk as run_risk_agent (Risk)
    participant SSE as support/event_queue.py

    View->>SSE: publish(user_message)
    View->>Maya: run_support_agent(msg, conv_id, order_id, user_id)
    Maya->>Tools: get_order_details / get_refund_history / check_delivery_status
    Maya->>RAG: search_knowledge_base(query)
    Maya->>SSE: publish(tool_call / tool_result) + AgentLog
    opt Refund decision required
        Maya->>Mgr: execute_tool("escalate_to_manager")
        Mgr->>SSE: publish(manager) + AgentLog
        opt Fraud suspected
            Mgr->>Risk: execute_tool("assess_fraud_risk")
            Risk->>Tools: get_customer_risk_profile(user_id)
            Risk->>SSE: publish(risk) + AgentLog
            Risk-->>Mgr: LOW / MEDIUM / HIGH verdict
        end
        Mgr-->>Maya: Approval or denial decision
    end
    Maya->>SSE: publish(final) + AgentLog + publish(DONE)
    Maya-->>View: final_reply
```

### Agent Roles and Tool Bindings

| Agent Function | System Prompt | Bound Tools | Dispatched Via `execute_tool()` |
| :--- | :--- | :--- | :--- |
| `run_support_agent` (Maya) | `SUPPORT_SYSTEM_PROMPT` (plain text only, 3 to 4 sentences max, never approves/denies refunds directly) | `get_order_details`, `get_refund_history`, `check_delivery_status`, `escalate_to_manager`, `search_knowledge_base` | Calls `tools.py` functions or delegates to `run_manager_agent()` |
| `run_manager_agent` | `MANAGER_SYSTEM_PROMPT` (approve, deny, or escalate to risk team) | `assess_fraud_risk` | Delegates to `run_risk_agent()` |
| `run_risk_agent` | `RISK_SYSTEM_PROMPT` (returns `Risk Level`, `Key Signals`, `Recommendation`) | `get_customer_risk_profile` | Calls `tools.get_customer_risk_profile()` |

## Tool Layer (`support/tools.py` and `support/tracking_data.py`)

- `get_order_details(order_id)`: Queries `orders.models.Order` and returns status, carrier, tracking number, delivery address, formatted `ordered_on`, and computed `days_since_order`.
- `get_refund_history(user_id)`: Queries `orders.models.RefundRequest` newest-first and returns `total_refund_requests` plus itemized history.
- `check_delivery_status(tracking_number, carrier)`: Looks up shipment status in `DELIVERY_DATA` (`support/tracking_data.py`), which contains mock entries for `BD99281733`, `DL44729103`, `EK556612309`, and `BD10293847`, falling back to a default `Unknown` payload if absent.
- `get_customer_risk_profile(user_id)`: Aggregates total orders, total refund requests, refunds created within the last 90 days, counts by status (`denied`, `approved`, `pending`), and `refund_to_order_ratio` rounded to 2 decimal places.
- `search_knowledge_base(query)`: Wraps `support/rag.py`'s `search_knowledge_base(query)` in `{"result": ...}`.

## RAG Pipeline (`support/rag.py`)

- **Vector Store:** Initializes `chromadb.PersistentClient(path="./chroma_db")` and gets or creates collection `coolbreeze_docs` using ChromaDB's `DefaultEmbeddingFunction()`.
- **Chunking (`chunk_text`):** Splits extracted PDF text on whitespace into word-aligned chunks of approximately 500 characters (`chunk_size=500`).
- **Indexing (`load_documents`):** Iterates over `.pdf` files in `support/documents/` (`product_faq.pdf`, `refund_policy.pdf`, `warranty_policy.pdf`), extracts page text via `pypdf.PdfReader`, chunks each file, and inserts records with IDs `<filename>_<index>`.
- **Retrieval (`search_knowledge_base`):** Queries `collection.query(query_texts=[query], n_results=3)` and joins the top 3 matched chunks with blank lines.

## Real-Time Pub/Sub Queue (`support/event_queue.py`)

- Maintains an in-memory dictionary `subscribers: dict[int, list[queue.Queue]]` keyed by `conversation_id`.
- `subscribe(conversation_id)` appends a new `queue.Queue()` for each connected dashboard tab.
- `publish(conversation_id, event)` pushes event dicts to every active queue for that conversation.
- `unsubscribe(conversation_id, q)` removes the queue on disconnect and deletes empty keys.
- `DONE = {"type": "done"}` signals the dashboard client to stop the loading spinner after `final` is emitted.
