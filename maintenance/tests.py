from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import MaintenanceRequest

class MaintenanceRequestTests(TestCase):
    def test_employee_sees_only_their_own_requests(self):
        User = get_user_model()
        employee = User.objects.create_user(username="employee_1")
        colleague = User.objects.create_user(username="employee_2")

        own_ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-01",
            description="Paper jams in tray one.",
            reported_by=employee,
        )
        other_ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-02",
            description="Scanner feeds two sheets at once.",
            reported_by=colleague,
        )

        self.client.force_login(employee)
        response = self.client.get(reverse("my_requests"))

        self.assertContains(response, own_ticket.description)
        self.assertNotContains(response, other_ticket.description)
    def test_owner_cannot_save_edit_after_work_starts(self):
        employee = get_user_model().objects.create_user(username="employee_1")
        ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-01",
            description="Paper jams in tray one.",
            reported_by=employee,
        )
        self.client.force_login(employee)
        edit_url = reverse("edit_request", kwargs={"ticket_id": ticket.pk})

        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 200)

        ticket.status = MaintenanceRequest.Status.IN_PROGRESS
        ticket.save(update_fields=["status"])

        response = self.client.post(edit_url, {
            "description": "Updated description from the open form.",
        })
        self.assertEqual(response.status_code, 404)

        ticket.refresh_from_db()
        self.assertEqual(ticket.description, "Paper jams in tray one.")
        self.assertEqual(ticket.status, MaintenanceRequest.Status.IN_PROGRESS)