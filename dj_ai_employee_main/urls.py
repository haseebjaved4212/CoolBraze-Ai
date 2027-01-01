"""Root URL configuration for the dj_ai_employee_main project.

Maps top-level routes for the Django admin site, root redirect, user
authentication, customer orders, and AI customer support features.

For more information on URL routing in Django, see:
https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import include, path
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView


urlpatterns = [
    # Django admin interface
    path('admin/', admin.site.urls),

    # Root path redirects visitors to the orders list page
    path('', RedirectView.as_view(url='/orders/'), name='home'),

    # Authentication endpoints using Django's built-in auth views
    path('login/', auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path('logout/', auth_views.LogoutView.as_view(), name="logout"),

    # Customer orders app routes (list and detail views)
    path('orders/', include('orders.urls')),

    # AI support app routes (chat, staff dashboard, and SSE streaming)
    path('support/', include('support.urls')),
]

