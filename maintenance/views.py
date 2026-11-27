from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import MaintenanceRequestForm
from .models import MaintenanceRequest

@login_required
def my_requests(request):
    tickets = MaintenanceRequest.objects.filter(
        reported_by=request.user
    ).order_by("-created_at")

    return render(request, "maintenance/my_requests.html", {"tickets": tickets})

@login_required
@require_http_methods(["GET", "POST"])
def create_request(request):
    if request.method == "POST":
        form = MaintenanceRequestForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.reported_by = request.user
            ticket.save()
            return redirect("my_requests")
    else:
        form = MaintenanceRequestForm()

    return render(request, "maintenance/create_request.html", {"form": form})