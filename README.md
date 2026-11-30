# Printer Maintenance Portal



This is a Django web application for reporting printer issues within a corporate office and tracking issue resolutions. An employee opens a request with the printer ID and a description of the issue. A technician picks up the request from the queue and updates its status as the fix for the issue progresses.



## User roles



| Role | What the user can do |
| --- | --- |
| Employee | Creates a request and view their own tickets. While a ticket is in open status, its owner can edit the issue description or confirm deletion. |
| Technician | View the reported issues queue, start work on a ticket, put it on hold with a reason, resume the work, and mark it as resolved once fix is done. |
| Administrator | Uses the Django admin site at `/admin/` to create employee and technician accounts and grant technicians the permissions to process the tickets and update the status. |

Once a technician starts work, the portal blocks employee edits and deletion, even if the employee opened the form while the ticket was still open.



## Local setup on Windows



The portal was tested with Python 3.13. From PowerShell, clone the repository, create a virtual environment, and install the project dependencies:



```powershell

git clone https://github.com/chejerlaomprakashreddy-svg/printer-maintenance-portal.git

cd printer-maintenance-portal

py -3.13 -m venv .venv

.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt

```

From the repository root, run this command once per fresh clone to create `.django-secret`. Django reads this file when it starts. Keep the file private and out of Git.



```powershell

.\\.venv\\Scripts\\python.exe -c "from secrets import token\_urlsafe; open('.django-secret', 'x', encoding='utf-8').write(token\_urlsafe(64))"

```



Then apply the database migrations and create a local administrator account:

```powershell

.\\.venv\\Scripts\\python.exe manage.py migrate

.\\.venv\\Scripts\\python.exe manage.py createsuperuser

```



Choose a username and password when prompted, (can skip the email address by pressing enter). Then start the development server:



```powershell

.\\.venv\\Scripts\\python.exe manage.py runserver

```



Open `http://127.0.0.1:8000/admin/` to manage accounts, or `http://127.0.0.1:8000/accounts/login/` to sign in to the portal.



### Create employee and technician accounts



1\. Sign in at `/admin/` with the superuser account created during setup.

2\. Under \*\*Users\*\*, create an employee account and a technician account. Leave \*\*Staff status\*\* and \*\*Superuser status\*\* unchecked for both.

3\. Open the technician account. Under \*\*User permissions\*\*, select \*\*Can change maintenance request status\*\*, move it to the chosen permissions list, and save. Leave the employee account with its default permissions.

4\. Sign out of the admin site. Sign in at `/accounts/login/` as the employee to create a request. Then sign out and sign in as the technician to see that request in the queue.



## Project structure



| Path | Purpose |
| --- | --- |
| `manage.py` | Runs Django commands for migrations, local development and testing. |
| `config/settings.py` | contains the project settings, including the database configuration. |
| `config/urls.py` | Maps URLs to the sign-in page, employee requests, technician queue and ticket actions. |
| `maintenance/models.py` | Defines maintenance requests, ticket statuses, hold reasons and the permission to change a ticket status. |
| `maintenance/forms.py` | Defines the request form that employees use to report a printer issue. |
| `maintenance/views.py` | Handles the employee requests and technician actions. Checks ticket ownership, permissions and ticket status before allowing modifications. |
| `maintenance/templates/` | Contains the sign-in page, employee request pages and technician queue. |
| `maintenance/static/maintenance/portal.css` | Styles the portal pages and action buttons. |
| `maintenance/migrations/` | Records modifications to the database schema and model permissions. |
| `maintenance/tests.py` | Tests ticket ownership, edit and delete restrictions, technician permissions and the ticket workflow. |
| `requirements.txt` | Lists the Python packages needed to install the project. |



## Testing



### Functional tests



Run the Django tests from the repository root:



```powershell

.\\.venv\\Scripts\\python.exe manage.py test --verbosity 2

```

The tests use Django’s force\_login() to sign in each test user before checking ticket ownership, technician permissions and workflow rules. Login-form password validation and post-login redirects are outside the scope of these seven tests.



All 7 tests passed on 29 November 2026. They covered:



| Test case | What the test verifies |
| --- | --- |
| Employee views their requests | The list shows the employee’s own ticket description and excludes another employee created ticket description. |
| Employee submits an edit after work starts | The edit page opens while the ticket is open. If technician starts work before the employee click submit the edit request, the update returns HTTP 404. The original description and the in-progress status are preserved. |
| Employee deletes an open ticket | Opening the delete confirmation page displays the ticket description and preserves the ticket. Submitting the confirmation deletes it and redirects the Employee to My Requests. |
| Colleague(other employee) attempts deletion | The deletion request returns HTTP 404 and the ticket remains in the database. |
| Employee confirms deletion after work starts | If technician starts work after the employee opens the confirmation page, submitting it returns HTTP 404. The ticket remains in progress. |
| Employee attempts technician actions | The queue and all four status actions return HTTP 403. Each rejected action preserves the ticket’s status and hold reason. |
| Technician completes the workflow | The ticket moves from Open to In progress, On hold, back to In progress, then Resolved. Each action redirects to the queue. The hold reason is saved and displayed, resuming clears it, and the resolved ticket disappears from the queue. |

### Static security scan



To repeat the scan with the same version of Bandit:



```powershell

.\\.venv\\Scripts\\python.exe -m pip install bandit==1.9.4

.\\.venv\\Scripts\\python.exe -m bandit -r .\\maintenance .\\config .\\manage.py -f txt

```



On 29 November 2026, Bandit scanned 536 lines of Python, reported zero findings and skipped zero files. The scan covered the Django application, project configuration and `manage.py`.



## Contributions and references



I implemented the maintenance request forms, employee request pages and technician queue. The portal assigns each new request to the signed-in employee and checks ownership and ticket status when an employee submits an edit or deletion. Technician actions require the `maintenance.change\_request\_status` permission.



Django provides the sign-in system, database models, forms and test client. I wrote the seven functional tests in `maintenance/tests.py` and used Bandit to scan the Python code.



\- \[Django 5.2 documentation](https://docs.djangoproject.com/en/5.2/)

\- \[Bandit documentation](https://bandit.readthedocs.io/)

