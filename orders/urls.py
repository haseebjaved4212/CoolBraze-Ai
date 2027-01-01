"""URL configuration for the orders app.

Included under the ``/orders/`` prefix by the project's root URLconf.
"""

from django.urls import path
from . import views


urlpatterns = [
    # List all orders belonging to the logged-in user.
    path('', views.orders_list, name='orders_list'),
    # Display details, refund history, and support chat history for one order.
    path('<int:order_id>/', views.order_detail, name='order_detail'),
]

