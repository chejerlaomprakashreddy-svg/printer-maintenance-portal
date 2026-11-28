from django.conf import settings
from django.db import models


class MaintenanceRequest(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"
        ON_HOLD = "on_hold", "On hold"

    printer_id = models.CharField(max_length=50)
    description = models.TextField(max_length=2000)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="maintenance_requests",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    hold_reason = models.CharField(max_length=250, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        permissions = [
            ("change_request_status", "Can change maintenance request status"),
        ]

    def __str__(self):
        return f"{self.printer_id} - {self.get_status_display()}"