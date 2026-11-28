from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import MaintenanceRequestEditForm, MaintenanceRequestForm
from .models import MaintenanceRequest
from django.http import Http404
from django.contrib.auth.views import LoginView
from django.urls import reverse
from django.http import HttpResponse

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

@login_required
@permission_required("maintenance.change_request_status", raise_exception=True)
@require_http_methods(["GET"])
def technician_queue(request):
    tickets = MaintenanceRequest.objects.filter(
        status__in=[
            MaintenanceRequest.Status.OPEN,
            MaintenanceRequest.Status.IN_PROGRESS,
            MaintenanceRequest.Status.ON_HOLD,
        ]
    ).order_by("created_at", "pk")

    return render(request, "maintenance/technician_queue.html", {"tickets": tickets})
class PortalLoginView(LoginView):
    def get_default_redirect_url(self):
        if self.request.user.has_perm("maintenance.change_request_status"):
            return reverse("technician_queue")
        return reverse("my_requests")

@login_required
@permission_required("maintenance.change_request_status", raise_exception=True)
@require_http_methods(["POST"])
def start_work(request, ticket_id):
    updated = MaintenanceRequest.objects.filter(
        pk=ticket_id,
        status=MaintenanceRequest.Status.OPEN,
    ).update(status=MaintenanceRequest.Status.IN_PROGRESS)

    if updated == 0:
        return HttpResponse(
            "This ticket is not available to start work. Refresh the technician queue.",
            status=409,
        )

    return redirect("technician_queue")

@login_required
@permission_required("maintenance.change_request_status", raise_exception=True)
@require_http_methods(["POST"])
def resolve_request(request, ticket_id):
    updated = MaintenanceRequest.objects.filter(
        pk=ticket_id,
        status=MaintenanceRequest.Status.IN_PROGRESS,
    ).update(status=MaintenanceRequest.Status.RESOLVED)

    if updated == 0:
        return HttpResponse(
            "Only an in-progress ticket can be resolved. Refresh the technician queue.",
            status=409,
        )

    return redirect("technician_queue")

@login_required
@permission_required("maintenance.change_request_status", raise_exception=True)
@require_http_methods(["POST"])
def put_on_hold(request, ticket_id):
    reason = request.POST.get("hold_reason", "").strip()

    if not reason or len(reason) > 250:
        return HttpResponse(
            "Enter a hold reason between 1 and 250 characters.",
            status=400,
        )

    updated = MaintenanceRequest.objects.filter(
        pk=ticket_id,
        status=MaintenanceRequest.Status.IN_PROGRESS,
    ).update(
        status=MaintenanceRequest.Status.ON_HOLD,
        hold_reason=reason,
    )

    if updated == 0:
        return HttpResponse(
            "Only an in-progress ticket can be put on hold. Refresh the technician queue.",
            status=409,
        )

    return redirect("technician_queue")

@login_required
@permission_required("maintenance.change_request_status", raise_exception=True)
@require_http_methods(["POST"])
def resume_work(request, ticket_id):
    updated = MaintenanceRequest.objects.filter(
        pk=ticket_id,
        status=MaintenanceRequest.Status.ON_HOLD,
    ).update(
        status=MaintenanceRequest.Status.IN_PROGRESS,
        hold_reason="",
    )

    if updated == 0:
        return HttpResponse(
            "Only an on-hold ticket can be resumed. Refresh the technician queue.",
            status=409,
        )

    return redirect("technician_queue")