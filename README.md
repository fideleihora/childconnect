# ChildSafeConnect — Django + SQLite

Rwanda's child protection platform, rebuilt from the React/Vite prototype with:

- **HTML** — Django templates in `templates/`
- **CSS** — `static/css/style.css` (design tokens from the original `design.ts`, plus a dark theme)
- **JavaScript** — `static/js/main.js` (plain JavaScript, no framework)
- **Django** — the `core` app (models, views, forms, admin)
- **SQLite** — `db.sqlite3`, created automatically

## Run it

```bash
# 1. (optional) create a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux

# 2. install Django
pip install -r requirements.txt

# 3. create the database and load the sample data
python manage.py migrate

# 4. create an admin account (use your email as the username)
python manage.py createsuperuser

# 5. start the server
python manage.py runserver
```

Open http://127.0.0.1:8000. The admin panel is at http://127.0.0.1:8000/admin/.

Run the tests with `python manage.py test`.

## Pages

| URL | Page |
|---|---|
| `/` | Home: hero, animated stats, services, process, roles, testimonials, alert sign-up |
| `/missing-children/` | Search and filters, details, share, report a sighting |
| `/vulnerable-families/` | **Restricted.** Filter by need and priority, donate, volunteer |
| `/talented-children/` | **Restricted.** Category filter, profile, one-time or monthly sponsorship |
| `/organizations/` | Search and category filter, call, email |
| `/report-case/` | 5-step report form: GPS, photo and document upload, anonymous option, draft saving |
| `/dashboard/` | Login required. 11 sections: overview charts, cases, messages, notifications, analytics, settings |
| `/accounts/login/`, `/accounts/register/` | Accounts. Sign in with your email address |

## Who can see vulnerable families and talented children

Only **administrators** and **members of a verified organization**. Everyone else is sent to the login page or shown a "Restricted access" page.

To give someone from an organization access:

1. They register an account on the website.
2. In the admin panel, open **Profiles** and choose their **Organization**.
3. Check that the organization is marked **Verified**. Removing that tick removes access for all its members.

Choosing the "NGO Staff" role at sign-up does not give access on its own.

## How it works

- Every form saves to SQLite. This includes reports, sightings, donations, volunteers, sponsorships, messages, newsletter sign-ups and profile settings.
- A **missing-child report** goes into the registry hidden. Staff publish it in the admin by ticking **Is published**.
- **Approved Social Workers and Police Officers, and Administrators** see every case and can change its status. Other users see only their own reports. Whoever reported the case is notified when its status changes.
- New Social Worker and Police Officer accounts must be **approved**: check who they are, then tick **Approved** under **Profiles** in the admin panel. Administrators get a notification when one registers.
- The **Administrator** role can't be chosen at sign-up. Set it in the admin panel.
- Uploaded files are saved in `media/case_files/`. Only images and PDFs up to 10 MB are accepted.
- Password-reset emails are printed in the terminal during development. To send real emails, set up SMTP in `childsafe/settings.py`.
- The chat assistant is rule-based (`core/chatbot.py`).
- Child photos load from Unsplash, so they need an internet connection.

## Before going live

Set the environment variables `DJANGO_SECRET_KEY` (a long random value), `DJANGO_DEBUG=0` and `DJANGO_ALLOWED_HOSTS=yourdomain.rw`. Then run `python manage.py collectstatic`.

## Project layout

```
childsafe/            settings.py, urls.py
core/
  models.py           database tables
  views.py            page logic and JSON APIs
  forms.py            validation
  admin.py            admin panel setup
  chatbot.py          chat assistant replies
  migrations/0002_seed_data.py   sample data from the prototype
  tests.py
templates/            base.html, _icons.html (icon set), core/*.html, registration/*.html
static/css/style.css
static/js/main.js
```
