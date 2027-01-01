# Orders App (`orders/`)

The `orders` app manages the product catalog, customer orders, and refund requests, and provides the customer-facing order list and order detail pages where the AI support chat widget is embedded.

## Directory Structure

```text
orders/
├── migrations/
├── __init__.py
├── admin.py       # Custom ModelAdmin list displays for Product, Order, and RefundRequest
├── apps.py        # AppConfig registration
├── models.py      # Product, Order, and RefundRequest ORM models
├── tests.py       # Unit tests placeholder
├── urls.py        # Routes mounted under /orders/
└── views.py       # orders_list and order_detail view handlers
```

## Data Models (`orders/models.py`)

```mermaid
erDiagram
    User ||--o{ Order : places
    Product ||--o{ Order : referenced_by
    Order ||--o{ RefundRequest : has
    User ||--o{ RefundRequest : submits
    Order ||--o{ Conversation : linked_in_support

    Product {
        int id PK
        string name
        text description
        decimal price
        string category
        bool in_stock
    }

    Order {
        int id PK
        int user_id FK
        int product_id FK
        string product_name
        decimal amount
        string status
        string carrier
        string tracking_number
        text delivery
        datetime created_at
        datetime updated_at
    }

    RefundRequest {
        int id PK
        int order_id FK
        int user_id FK
        text reason
        string status
        datetime created_at
    }
```

- **`Product`:** Stores catalog metadata (`name`, `description`, `price`, `category`, `in_stock`).
- **`Order`:** Links a `User` (`CASCADE`) and `Product` (`SET_NULL`, preserving history via `product_name`). Status choices are `pending`, `dispatched`, `delivered`, and `cancelled`. Includes `carrier`, `tracking_number`, and `delivery` address/notes.
- **`RefundRequest`:** Links an `Order` and `User` with a text `reason`, `created_at`, and `status` (`pending`, `approved`, `denied`).

## Routes and Views (`orders/urls.py` and `orders/views.py`)

| URL Pattern | View Function | Template Rendered | Cross-App Connections |
| :--- | :--- | :--- | :--- |
| `/orders/` (`orders_list`) | `views.orders_list` (`@login_required`) | `templates/orders_list.html` | Queries `Order.objects.filter(user=request.user)` |
| `/orders/<int:order_id>/` (`order_detail`) | `views.order_detail` | `templates/order_detail.html` | Queries `Order`, `RefundRequest`, and `support.models.Conversation` (with chronological `conversation.messages`) |

### Connection to the `support` App
1. `orders/views.py` imports `Conversation` from `support.models` to preload any existing chat transcript (`previous_messages`) on the order detail page.
2. `support/models.py` links `Conversation.order` via a ForeignKey to `orders.models.Order`.
3. `support/tools.py` imports `Order` and `RefundRequest` from `orders.models` to power `get_order_details`, `get_refund_history`, and `get_customer_risk_profile`.
4. `templates/order_detail.html` sends new chat messages directly to `POST /support/chat/<order_id>/`.

## Django Admin (`orders/admin.py`)
Registers custom `ModelAdmin` views:
- `ProductAdmin`: displays `name`, `price`, `category`, `in_stock`.
- `OrderAdmin`: displays `user`, `product_name`, `amount`, `status`, `carrier`, `tracking_number`.
- `RefundRequestAdmin`: displays `order`, `user`, `reason`, `status`, `created_at`.
