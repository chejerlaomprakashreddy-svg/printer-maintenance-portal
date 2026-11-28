"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from maintenance import views


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", views.PortalLoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(
        next_page="login"
    ), name="logout"),
    path("requests/new/", views.create_request, name="create_request"),
    path("requests/<int:ticket_id>/edit/", views.edit_request, name="edit_request"),
    path("requests/<int:ticket_id>/delete/", views.delete_request, name="delete_request"),
    path("", views.my_requests, name="my_requests"),
    path("technician/queue/", views.technician_queue, name="technician_queue"),
    path("technician/requests/<int:ticket_id>/start/", views.start_work, name="start_work"),
    path("technician/requests/<int:ticket_id>/resolve/", views.resolve_request, name="resolve_request"),
    path("technician/requests/<int:ticket_id>/hold/", views.put_on_hold, name="put_on_hold"),
    path("technician/requests/<int:ticket_id>/resume/", views.resume_work, name="resume_work"),
]