\# Printer Maintenance Portal



This is a Django web application for reporting printer issues within a corporate office and tracking issue resolutions. An employee opens a request with the printer ID and a description of the issue. A technician picks up the request from the queue and updates its status as the fix for the issue progresses.



\## User roles



| Role | What the user can do |

| --- | --- |

| Employee | Creates a request and view their own tickets. While a ticket is in open status, its owner can edit the issue description or confirm deletion. |

| Technician | View the reported issues queue, start work on a ticket, put it on hold with a reason, resume the work, and mark it as resolved once fix is done. |



Once a technician starts work, the portal blocks employee edits and deletion, even if the employee opened the form while the ticket was still open.



\## Local setup on Windows



The portal was tested with Python 3.13. From PowerShell, clone the repository, create a virtual environment, and install the project dependencies:



```powershell

git clone https://github.com/chejerlaomprakashreddy-svg/printer-maintenance-portal.git

cd printer-maintenance-portal

py -3.13 -m venv .venv

.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt

```

From the repository root, apply the database migrations and create a local administrator account:



```powershell

.\\.venv\\Scripts\\python.exe manage.py migrate

.\\.venv\\Scripts\\python.exe manage.py createsuperuser

```



Choose a username and password when prompted. Then start the development server:



```powershell

.\\.venv\\Scripts\\python.exe manage.py runserver

```



Open `http://127.0.0.1:8000/admin/` to manage accounts, or `http://127.0.0.1:8000/accounts/login/` to sign in to the portal.



\### Create employee and technician accounts



1\. Sign in at `/admin/` with the superuser account created during setup.

2\. Under \*\*Users\*\*, create an employee account and a technician account. Leave \*\*Staff status\*\* and \*\*Superuser status\*\* unchecked for both.

3\. Open the technician account. Under \*\*User permissions\*\*, select \*\*Can change maintenance request status\*\*, move it to the chosen permissions list, and save. Leave the employee account with its default permissions.

4\. Sign out of the admin site. Sign in at `/accounts/login/` as the employee to create a request. Then sign out and sign in as the technician to see that request in the queue.



\## Project structure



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

