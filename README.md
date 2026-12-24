# CampusShare

CampusShare is a browser based campus item lending application built with Flask and SQLite. Students can create accounts, share listings, find items, borrow them for seven days, and keep track of returns.

## Run locally

1. Install Python 3.10 or newer.
2. From this folder, create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the app dependency and start the development server:

   ```bash
   pip install -r requirements.txt
   python app.py
   ```

4. Open `http://127.0.0.1:5000` in a browser and create an account.

The app creates `campusshare.db` in this folder the first time it runs. SQLite is an open source relational database and requires no separate server for local development. Set `SECRET_KEY` to a long random value before deploying. Set `CAMPUSSHARE_DB` to use a different database file.

## Features

- Register and log in with a username or email. Passwords are stored as Werkzeug password hashes.
- Search listings by name or description and filter by category.
- Create, update, and delete item listings. Owners control their own listings.
- Borrow an available item for seven days, then mark it returned.
- View both items borrowed and items lent, including loan history.
- Database constraints protect unique accounts, valid categories and conditions, foreign keys, and one active loan per item.

## Database design

```mermaid
erDiagram
    USERS ||--o{ ITEMS : owns
    USERS ||--o{ LOANS : borrows
    CATEGORIES ||--o{ ITEMS : classifies
    ITEMS ||--o{ LOANS : has_history
    USERS {
        int user_id PK
        string username UK
        string email UK
        string password_hash
        datetime created_at
    }
    CATEGORIES {
        int category_id PK
        string name UK
    }
    ITEMS {
        int item_id PK
        int owner_id FK
        int category_id FK
        string name
        string description
        string condition
        datetime created_at
    }
    LOANS {
        int loan_id PK
        int item_id FK
        int borrower_id FK
        datetime requested_at
        date due_date
        datetime returned_at
    }
```

The tables are in third normal form for the current requirements: account facts belong in `users`, category names are kept once in `categories`, listing facts belong in `items`, and each borrowing event belongs in `loans`. Foreign keys connect those facts without repeating names or descriptions in loan records. A returned loan stays in the database as history; `returned_at IS NULL` identifies an active loan.

## Application paths

| Path | Purpose |
| --- | --- |
| `/` | Browse, search, and filter items |
| `/register`, `/login`, `/logout` | Account access |
| `/items/new` | Add a listing |
| `/items/<id>/edit`, `/items/<id>/delete` | Manage an owned listing |
| `/items/<id>/borrow` | Borrow an available item |
| `/loans` | View borrowed and lent items |
| `/loans/<id>/return` | Mark a loan returned |

The fuller requirements analysis, ER design, relational schema, and normalization notes are in [`docs/project-design.md`](docs/project-design.md). The manual test steps are in [`docs/manual-test-plan.md`](docs/manual-test-plan.md); fill in observed results only after running each case.

## Suggested course submission additions

- Draw a final ER diagram in the format required by your instructor and include the relational schema and normalization explanation in the report.
- Prepare a test case table covering registration validation, login errors, search, listing create/edit/delete, borrowing, duplicate borrowing prevention, access control, and returns.
- Add screenshots and a short demo script after you have populated the app with sample student accounts and listings.
- Run on a trusted host or in Docker if the instructor expects a remotely accessible deployment. The built-in Flask server is for local development.
