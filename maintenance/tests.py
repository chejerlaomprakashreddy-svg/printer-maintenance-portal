from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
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

class DeleteRequestTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner")
        self.colleague = User.objects.create_user(username="colleague")
        self.ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-TEST",
            description="Temporary deletion test",
            reported_by=self.owner,
        )
        self.url = reverse("delete_request", kwargs={"ticket_id": self.ticket.pk})

    def test_owner_can_confirm_deletion_of_open_ticket(self):
        self.client.force_login(self.owner)

        confirmation = self.client.get(self.url)
        self.assertContains(confirmation, self.ticket.description)
        self.assertTrue(MaintenanceRequest.objects.filter(pk=self.ticket.pk).exists())

        response = self.client.post(self.url)
        self.assertRedirects(response, reverse("my_requests"))
        self.assertFalse(MaintenanceRequest.objects.filter(pk=self.ticket.pk).exists())

    def test_colleague_cannot_delete_ticket(self):
        self.client.force_login(self.colleague)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(MaintenanceRequest.objects.filter(pk=self.ticket.pk).exists())

    def test_owner_cannot_confirm_deletion_after_work_starts(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 200)

        self.ticket.status = MaintenanceRequest.Status.IN_PROGRESS
        self.ticket.save(update_fields=["status"])

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 404)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, MaintenanceRequest.Status.IN_PROGRESS)

class TechnicianWorkflowTests(TestCase):
    def test_technician_can_start_hold_resume_and_resolve_ticket(self):
        User = get_user_model()
        reporter = User.objects.create_user(username="test_reporter")
        technician = User.objects.create_user(username="test_technician")
        permission = Permission.objects.get(
            content_type__app_label="maintenance",
            content_type__model="maintenancerequest",
            codename="change_request_status",
        )
        technician.user_permissions.add(permission)
        self.client.force_login(technician)

        ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-02",
            description="Duplex unit needs repair.",
            reported_by=reporter,
        )
        queue_url = reverse("technician_queue")
        ticket_args = {"ticket_id": ticket.pk}
        self.assertEqual(ticket.status, MaintenanceRequest.Status.OPEN)

        response = self.client.post(reverse("start_work", kwargs=ticket_args))
        self.assertRedirects(response, queue_url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, MaintenanceRequest.Status.IN_PROGRESS)

        reason = "Waiting for a replacement duplex unit"
        response = self.client.post(
            reverse("put_on_hold", kwargs=ticket_args),
            {"hold_reason": reason},
        )
        self.assertRedirects(response, queue_url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, MaintenanceRequest.Status.ON_HOLD)
        self.assertEqual(ticket.hold_reason, reason)
        self.assertContains(self.client.get(queue_url), reason)
        response = self.client.post(reverse("resume_work", kwargs=ticket_args))
        self.assertRedirects(response, queue_url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, MaintenanceRequest.Status.IN_PROGRESS)
        self.assertEqual(ticket.hold_reason, "")

        response = self.client.post(reverse("resolve_request", kwargs=ticket_args))
        self.assertRedirects(response, queue_url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, MaintenanceRequest.Status.RESOLVED)
        self.assertNotContains(self.client.get(queue_url), ticket.printer_id)

    def test_employee_cannot_access_queue_or_change_ticket_status(self):
        employee = get_user_model().objects.create_user(username="test_employee")
        self.client.force_login(employee)

        response = self.client.get(reverse("technician_queue"))
        self.assertEqual(response.status_code, 403)

        status = MaintenanceRequest.Status
        cases = [
            ("start_work", status.OPEN, "", {}),
            ("put_on_hold", status.IN_PROGRESS, "", {"hold_reason": "Waiting for parts"}),
            ("resume_work", status.ON_HOLD, "Waiting for parts", {}),
            ("resolve_request", status.IN_PROGRESS, "", {}),
        ]

        for action, initial_status, initial_reason, form_data in cases:
            with self.subTest(action=action):
                ticket = MaintenanceRequest.objects.create(
                    printer_id="PRN-02",
                    description="Duplex unit needs repair.",
                    reported_by=employee,
                    status=initial_status,
                    hold_reason=initial_reason,
                )
                url = reverse(action, kwargs={"ticket_id": ticket.pk})
                response = self.client.post(url, form_data)

                self.assertEqual(response.status_code, 403)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, initial_status)
                self.assertEqual(ticket.hold_reason, initial_reason)
