from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import MaintenanceRequestEditForm, MaintenanceRequestForm
from .models import MaintenanceRequest
from django.http import Http404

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

@login_required
@require_http_methods(["GET", "POST"])
def edit_request(request, ticket_id):
    editable_tickets = MaintenanceRequest.objects.filter(
        reported_by=request.user,
        status=MaintenanceRequest.Status.OPEN,
    )
    ticket = get_object_or_404(editable_tickets, pk=ticket_id)

    if request.method == "POST":
        form = MaintenanceRequestEditForm(request.POST, instance=ticket)
        if form.is_valid():
            updated = editable_tickets.filter(pk=ticket_id).update(
                description=form.cleaned_data["description"]
            )
            if updated == 0:
                raise Http404("This request is no longer available to edit.")
            return redirect("my_requests")
    else:
        form = MaintenanceRequestEditForm(instance=ticket)

    return render(request, "maintenance/edit_request.html", {
        "form": form,
        "ticket": ticket,
    })

@login_required
@require_http_methods(["GET", "POST"])
def delete_request(request, ticket_id):
    deletable_tickets = MaintenanceRequest.objects.filter(
        pk=ticket_id,
        reported_by=request.user,
        status=MaintenanceRequest.Status.OPEN,
    )

    if request.method == "POST":
        deleted_count, _ = deletable_tickets.delete()
        if deleted_count == 0:
            raise Http404("This request is no longer available to delete.")
        return redirect("my_requests")

    ticket = get_object_or_404(deletable_tickets)
    return render(request, "maintenance/delete_request.html", {"ticket": ticket})