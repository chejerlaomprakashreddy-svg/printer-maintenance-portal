# Printer Maintenance Portal

## Overview

This is a Django web application for reporting printer issues in a corporate office and tracking each request until it is resolved. An employee opens a request with a printer ID and a description of the issue. A technician picks the request from the queue and updates its status as the fix for the issue progresses. An administrator manages the user accounts and the technician permission through Django admin.

The portal was built as an individual secure web development project. It uses Django 5.2, SQLite for local storage and server-rendered HTML templates.

## Features and Security Objectives

### Employee

- Sign in and sign out.
- Create a request with a printer ID and description.
- View only their own requests, including Open, In progress, On hold and Resolved tickets.
- Edit the description while the ticket is Open.
- Delete an Open ticket after confirming on a separate page.
- See the hold reason when a technician puts the ticket on hold.

Once a technician starts work, the employee can no longer edit or delete the ticket. A form opened for editing before work started returns 404 on submit and does not change the ticket description.

### Technician

- View the queue of Open, In progress and On hold tickets.
- Start work on an Open ticket.
- Put an In progress ticket on hold with a reason of 1 to 250 characters.
- Resume an On hold ticket.
- Mark an In progress ticket as Resolved.

Resolved tickets leave the queue but remain visible to the employee who reported them. Invalid status transitions, such as resolving an Open ticket, are rejected.

### Administrator

- Create employee and technician accounts in `/admin/`.
- Assign the `Can change maintenance request status` permission to technicians.
- Reset passwords and deactivate accounts.

Technicians are ordinary users with the custom permission; they are not staff or superusers.

### Security objectives

- Require authentication for every portal page.
- Enforcement of role permissions and ticket ownership on the server, not only in the interface.
- Store passwords with Django's salted PBKDF2 hasher and the four configured password validators.
- Protect session cookies and rotate the session ID at login.
- Require a CSRF token for every state transition request and use POST for those actions.
- Validate form input on the server and escape all user-controlled output.
- Keep production settings separate from local development, with HTTPS, secure cookies and HSTS enabled.
- Reject invalid ticket state changes rather than allowing arbitrary status updates.

## Project Structure

```text
printer-maintenance-portal/
├── manage.py
├── requirements.txt
├── config/
│   ├── settings.py          # local development settings
│   ├── settings_prod.py     # production overrides
│   └── urls.py              # login, requests, technician queue, admin
└── maintenance/
    ├── models.py            # MaintenanceRequest, statuses and permission
    ├── forms.py             # create and edit forms
    ├── views.py             # request lifecycle and access checks
    ├── admin.py             # Django admin entry point
    ├── tests.py             # seven functional tests
    ├── test_security.py     # ten security regression tests
    ├── templates/           # login, employee and technician html pages
    └── static/              # portal css stylesheet
```

The `config` package contains the project settings and URL routing. The `maintenance` app contains the domain model, views, forms, templates and tests. Database changes are recorded in `maintenance/migrations/`.

## Setup and Installation Instructions

These steps assume Windows and PowerShell. The project was tested with Python 3.13 and Django 5.2.

1. Clone the repository and enter the project folder:

```powershell
git clone https://github.com/chejerlaomprakashreddy-svg/printer-maintenance-portal.git
cd printer-maintenance-portal
```

2. Create and activate a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install the dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

4. Create the local secret key. Django reads it from `.django-secret`, which is ignored by Git:

```powershell
.\.venv\Scripts\python.exe -c "from secrets import token_urlsafe; open('.django-secret', 'x', encoding='utf-8').write(token_urlsafe(64))"
```

5. Apply the database migrations:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```

6. Create the administrator account:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

7. Start the development server:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

8. Open `http://127.0.0.1:8000/admin/` with the superuser account. Under **Users**, create an employee and a technician. Leave **Staff status** and **Superuser status** unchecked for both. Open the technician account, add **Can change maintenance request status** to the chosen permissions and save.

9. Sign in at `http://127.0.0.1:8000/accounts/login/` as the employee to create a request, then sign in as the technician to see it in the queue.

To reset the local database, stop the server, delete `db.sqlite3`, run `manage.py migrate` again and recreate the superuser.

## Usage Guidelines

### Employee

Open **My requests** after signing in. Use **Create request** to submit a printer ID and description. While a request is Open, the ticket shows **Edit description** and **Delete request** actions. Deleting opens a confirmation page first. After a technician starts work, those actions disappear. Submitting a stale form later returns a 404 error and leaves the ticket unchanged.

### Technician

Signing in redirects a technician to the queue. The queue lists Open, In progress and On hold tickets with the printer ID, description, reporter and status. Use **Start work**, **Put on hold** with a reason, **Resume work** and **Mark resolved**. Resolved tickets leave the queue.

### Administrator

Use `/admin/` to create and manage accounts. The employee account needs no extra permissions. The technician account needs only `Can change maintenance request status`.

### Blocked actions

- Signed-out users are redirected to the login page.
- An employee opening the technician queue receives 403.
- An employee posting a technician action receives 403 and the ticket is unchanged.
- An employee opening another employee's edit or delete URL receives 404.
- A missing CSRF token on a POST returns 403.
- Resolving an Open ticket directly returns 409.

## Security Improvements

- **Authentication:** every portal view uses `@login_required`; the login page is the only public page.
- **Authorization:** employees can only query their own requests, and every technician view requires the custom permission. Object-level access failures return 404 rather than leaking whether a ticket exists.
- **Password storage:** Django's PBKDF2 hasher and all four password validators are enabled. The secret key is read from `.django-secret` or `DJANGO_SECRET_KEY`, never from source code.
- **CSRF:** the CSRF middleware is enabled, every form includes a token, and edit, delete, start, hold, resume, resolve and logout are POST-only.
- **Session management:** the session ID rotates at login, cookies are HttpOnly and SameSite=Lax, and the session expires after 30 minutes of inactivity.
- **SQL injection:** all database access uses the Django ORM. There is no raw SQL, cursor or `.extra()` call.
- **Cross-site scripting:** templates autoescape user data and no view uses `safe` or `mark_safe`.
- **State changes:** edit, delete and technician actions use status-filtered updates. A stale form cannot overwrite a ticket after work starts, and invalid status transitions are rejected.
- **Production configuration:** `config/settings_prod.py` sets `DEBUG=False`, restricts allowed hosts, redirects to HTTPS, marks session and CSRF cookies Secure, and enables HSTS. `manage.py check --deploy --settings=config.settings_prod` reports no issues.
- **Browser headers:** `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` and `Referrer-Policy: same-origin` are set.
- **Input validation.** When an employee submits a request, the server checks that the printer ID and issue description are present. The printer ID is limited to 50 characters and the description to 2,000 characters.

## Testing Process

### Automated tests

Run the full suite from the repository root:

```powershell
.\.venv\Scripts\python.exe manage.py test --verbosity 2
```

The suite contains 17 tests: seven functional tests in `maintenance/tests.py` and ten security regression tests in `maintenance/test_security.py`. They cover ticket ownership, editing and deletion rules, the technician workflow, permission denial, the authentication boundary, CSRF, session rotation, POST-only logout, IDOR, SQL injection, XSS, mass assignment, security headers and invalid transitions.

### Static analysis

Bandit is used for static application security testing:

```powershell
.\.venv\Scripts\python.exe -m pip install bandit==1.9.4
.\.venv\Scripts\python.exe -m bandit -r .\maintenance .\config .\manage.py -f txt
```

On 1 December 2026 Bandit 1.9.4 scanned 737 lines of Python and reported two low-severity findings in `maintenance/test_security.py`. Both flagged a hard-coded password used by the automated tests. The scan reported no medium or high-severity findings.

# ## Manual security checks

The main manual checks were:

- SQL injection payloads in the login form and in `printer_id` were rejected or stored as plain text, not executed.
- A `<script>` payload in a description and an `<img onerror>` payload in a hold reason were escaped in the rendered pages.
- A POST without a CSRF token returned 403 and created no record.
- A colleague opening another employee's edit or delete URL received 404 and the ticket was unchanged.
- An employee opening the queue or posting a technician action received 403.
- The session ID changed after login, and a GET request to the logout URL returned 405.
- A login attempt with an external `next` URL stayed on the portal.

### Deployment check

```powershell
.\.venv\Scripts\python.exe manage.py check --deploy --settings=config.settings_prod
```

This reports no issues. Before the production settings were added, the same check reported six warnings covering HSTS, HTTPS redirect, secure cookies, and `DEBUG` and `ALLOWED_HOSTS`.

### Known limitations

Login throttling, audit logging, and two-factor authentication are not implemented. They are recorded as future work in the report. SQLite is used for the local demo; a production deployment would use PostgreSQL. The admin site remains at the default `/admin/` path and is protected by a password only.

## Contributions and References

I developed this portal for the Secure Web Development individual project at the National College of Ireland. Project-specific contributions include the maintenance request model and workflow, the employee pages, the technician queue, the permission and ownership checks, the templates and styling, the production settings and the tests. Django provides authentication, the ORM (Object Relational Mapper), migrations, the admin site, CSRF protection, template escaping, and the test client. Bandit was used for static analysis.

- [Django 5.2 documentation](https://docs.djangoproject.com/en/5.2/)
- [Django 5.2.19 release notes](https://docs.djangoproject.com/en/5.2/releases/5.2.19/)
- [Bandit documentation](https://bandit.readthedocs.io/)
- [OWASP Top 10:2025](https://top10.owasp.org/2025/)
- [OWASP Cross-Site Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
