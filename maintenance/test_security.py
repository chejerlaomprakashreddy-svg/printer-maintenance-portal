"""Security regression tests for the Printer Maintenance Portal.

These tests complement the functional tests in tests.py. They cover the
authentication boundary, CSRF, session rotation, object-level authorization,
injection/output encoding, mass assignment, security headers and the
technician state machine.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from .models import MaintenanceRequest


def make_user(username, password="Str0ng-Pass-123"):
    return get_user_model().objects.create_user(username=username, password=password)


class AuthenticationBoundaryTests(TestCase):
    def test_protected_views_require_login(self):
        protected_urls = [
            reverse("my_requests"),
            reverse("create_request"),
            reverse("technician_queue"),
            reverse("edit_request", args=[1]),
            reverse("delete_request", args=[1]),
            reverse("start_work", args=[1]),
            reverse("resolve_request", args=[1]),
            reverse("put_on_hold", args=[1]),
            reverse("resume_work", args=[1]),
        ]

        for url in protected_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response["Location"])


class CSRFProtectionTests(TestCase):
    def test_create_request_without_token_is_rejected(self):
        owner = make_user("csrf_owner")
        client = Client(enforce_csrf_checks=True)
        client.force_login(owner)

        response = client.post(
            reverse("create_request"),
            {"printer_id": "PRN-01", "description": "No CSRF token"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(MaintenanceRequest.objects.count(), 0)


class SessionSecurityTests(TestCase):
    def test_session_key_rotates_on_login(self):
        user = make_user("session_user", "Str0ng-Pass-123")
        client = Client()
        client.get(reverse("login"))

        session = client.session
        session["probe"] = "before-login"
        session.save()
        before = client.cookies["sessionid"].value

        self.assertTrue(client.login(username=user.username, password="Str0ng-Pass-123"))

        after = client.cookies["sessionid"].value
        self.assertNotEqual(before, after)

    def test_logout_requires_post(self):
        user = make_user("logout_user")
        self.client.force_login(user)

        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("login"))


class ObjectAuthorizationTests(TestCase):
    def test_colleague_cannot_edit_ticket(self):
        owner = make_user("owner_user")
        colleague = make_user("colleague_user")
        ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-01",
            description="Original description",
            reported_by=owner,
        )
        self.client.force_login(colleague)
        url = reverse("edit_request", args=[ticket.pk])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(
            self.client.post(url, {"description": "Hijacked"}).status_code,
            404,
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.description, "Original description")


class InjectionAndOutputTests(TestCase):
    def setUp(self):
        self.owner = make_user("injection_owner")
        self.client.force_login(self.owner)

    def test_xss_payload_is_escaped_in_the_list(self):
        payload = "<script>alert('XSS')</script>"
        response = self.client.post(
            reverse("create_request"),
            {"printer_id": "PRN-XSS", "description": payload},
            follow=True,
        )

        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, "<script>alert('XSS')</script>")

    def test_sql_injection_payload_is_stored_literally(self):
        payload = "PRN-01' OR '1'='1"
        self.client.post(
            reverse("create_request"),
            {"printer_id": payload, "description": "SQL injection probe"},
        )

        ticket = MaintenanceRequest.objects.get(reported_by=self.owner)
        self.assertEqual(ticket.printer_id, payload)
        self.assertEqual(MaintenanceRequest.objects.count(), 1)

    def test_mass_assignment_is_ignored(self):
        other = make_user("mass_assignment_other")
        self.client.post(
            reverse("create_request"),
            {
                "printer_id": "PRN-MASS",
                "description": "Mass assignment probe",
                "status": MaintenanceRequest.Status.RESOLVED,
                "reported_by": other.pk,
            },
        )

        ticket = MaintenanceRequest.objects.get(printer_id="PRN-MASS")
        self.assertEqual(ticket.status, MaintenanceRequest.Status.OPEN)
        self.assertEqual(ticket.reported_by, self.owner)


class SecurityHeaderTests(TestCase):
    def test_security_headers_are_present(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["Referrer-Policy"], "same-origin")


class WorkflowGuardTests(TestCase):
    def test_invalid_status_transition_is_rejected(self):
        reporter = make_user("workflow_reporter")
        technician = make_user("workflow_technician")
        technician.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="maintenance",
                content_type__model="maintenancerequest",
                codename="change_request_status",
            )
        )
        ticket = MaintenanceRequest.objects.create(
            printer_id="PRN-02",
            description="Open ticket cannot be resolved directly",
            reported_by=reporter,
        )
        self.client.force_login(technician)

        response = self.client.post(reverse("resolve_request", args=[ticket.pk]))

        self.assertEqual(response.status_code, 409)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, MaintenanceRequest.Status.OPEN)
