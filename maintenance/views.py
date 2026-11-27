from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import MaintenanceRequest


@login_required
def my_requests(request):
    tickets = MaintenanceRequest.objects.filter(
        reported_by=request.user
    ).order_by("-created_at")

    return render(request, "maintenance/my_requests.html", {"tickets": tickets})