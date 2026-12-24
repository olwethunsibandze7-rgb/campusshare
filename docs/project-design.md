# CampusShare: requirements and database design

## 1. Project overview

CampusShare is a web application for students who want to lend and borrow useful campus items. A registered student can publish a listing, browse and filter listings, borrow an available item for seven days, and record a return. Listing owners can edit or remove eligible listings. The app uses Flask and an SQLite database.

### Project goal

Make it easier for students to find short-term access to useful items already owned by other students, while keeping a clear record of who borrowed each item and whether it was returned.

### Scope

Included in this version:

- Student registration and username/email login.
- Item listing, editing, deletion, search, and category filtering.
- Borrowing an available item and recording a return.
- Separate views of items borrowed and items lent.
- Relational storage with foreign keys and database constraints.

Outside the current version:

- Payment, chat, image uploads, email reminders, ratings, and administrator moderation.
- Remote hosting and production operations. The application currently runs locally; a deployment host can be added if required by the course.

## 2. Users and use cases

There is one application role: a registered student. The same student may be an item owner in one transaction and a borrower in another.

| Use case | Main flow | Result |
| --- | --- | --- |
| Register | Enter a username, email, and password | A unique account is created; the password is stored as a hash |
| Log in | Enter username or email and password | A session is created for a valid account |
| Browse/search | Open the item shelf, search text, or select a category | Matching listings and availability are shown |
| List an item | Enter name, category, condition, and description | A listing is linked to its owner |
| Edit a listing | Owner changes listing fields | The listing is updated if it has no active loan |
| Delete a listing | Owner requests deletion | The listing is deleted only when no loan history references it |
| Borrow an item | A student borrows an available item | A loan record is created with a due date seven days later |
| Return an item | Borrower or item owner marks an active loan returned | The return timestamp is recorded and the item becomes available |
| Review loans | Open My loans | Borrowed and lent records are shown with due dates and status |

## 3. Functional requirements

| ID | Requirement | Implemented in |
| --- | --- | --- |
| FR-01 | The system shall let a student create an account with a unique username and email. | `/register` |
| FR-02 | The system shall validate required account fields and reject short passwords. | Registration validation |
| FR-03 | The system shall authenticate by username or email and report invalid credentials. | `/login` |
| FR-04 | The system shall let a signed-in student create an item listing. | `/items/new` |
| FR-05 | The system shall let the listing owner update or delete their listing, subject to loan-history rules. | Item edit/delete routes |
| FR-06 | The system shall list items and support text search and category filtering. | `/` |
| FR-07 | The system shall let a student borrow another student's available item. | Item borrow route |
| FR-08 | The system shall prevent the owner from borrowing their own item and prevent concurrent active loans for one item. | Borrow logic and unique partial index |
| FR-09 | The system shall let the borrower or owner record an item's return. | Loan return route |
| FR-10 | The system shall show a user's active and historical borrowed/lent records. | `/loans` |

## 4. Non-functional requirements and rules

- The interface is browser based and adapts to narrow screens.
- Passwords are stored using Werkzeug's password hashing utility, not as plain text.
- SQL values from forms are passed as parameters.
- Foreign key checks are enabled for each SQLite connection.
- A user may only edit or delete their own listing.
- A loan is active while `returned_at` is `NULL`.
- The borrowing period is seven days from the date the loan is created.
- An item cannot have more than one active loan.
- Loan records remain for history, so an item with any loan history cannot be deleted in this version.

## 5. Conceptual ER design

```mermaid
erDiagram
    USERS ||--o{ ITEMS : owns
    USERS ||--o{ LOANS : borrows
    CATEGORIES ||--o{ ITEMS : classifies
    ITEMS ||--o{ LOANS : has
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

### Cardinality and participation

- A user may own zero or many items; each item has exactly one owner.
- A category may classify zero or many items; each item has exactly one category.
- A user may borrow zero or many items over time; each loan has exactly one borrower.
- An item may have zero or many loan records over its lifetime; each loan belongs to exactly one item.
- The partial unique index restricts the item-to-loans relationship to at most one active loan at a time.

## 6. Relational schema

- `users(user_id PK, username UQ, password_hash, email UQ, created_at)`
- `categories(category_id PK, name UQ)`
- `items(item_id PK, owner_id FK -> users.user_id, category_id FK -> categories.category_id, name, description, condition, created_at)`
- `loans(loan_id PK, item_id FK -> items.item_id, borrower_id FK -> users.user_id, requested_at, due_date, returned_at)`

`condition` is constrained to `New`, `Good`, or `Fair`. Usernames, emails, and category names are unique without regard to letter case. Foreign keys use `RESTRICT` so referenced users, categories, and items cannot be removed while dependent records remain.

## 7. Normalization

The schema is in third normal form for the current requirements.

1. **First normal form:** each column stores one value and each row has a primary key. Categories are not stored as a comma-separated list; an item has one `category_id`.
2. **Second normal form:** the tables use single-column primary keys, and each non-key attribute describes the whole key. For example, `due_date` and `returned_at` describe one `loan_id`.
3. **Third normal form:** non-key attributes depend on their table key rather than on another non-key attribute. `category.name` is stored once in `categories`, not repeated on every item. Owner account details are stored in `users`, not copied to `items` or `loans`.

Key functional dependencies include:

- `user_id -> username, password_hash, email, created_at`; unique constraints also make `username` and `email` candidate keys.
- `category_id -> name`; `name` is also unique.
- `item_id -> owner_id, category_id, name, description, condition, created_at`.
- `loan_id -> item_id, borrower_id, requested_at, due_date, returned_at`.

Availability is derived from the absence of an active loan rather than stored as a second, potentially inconsistent item status. Historical loans are preserved by recording `returned_at`.

## 8. Main database operations

| Operation | Example action |
| --- | --- |
| Create/insert | Register user, add an item, create a loan |
| Read/query | Search items, filter categories, show loan history |
| Update | Edit an item or mark a loan returned |
| Delete | Delete an owned item with no loan history |

## 9. Deployment and limitations

For local development, install `requirements.txt` and run `python app.py`; the database file is created beside the application. Set a strong `SECRET_KEY` before deploying. The Flask development server is intended for local development and should be replaced with a production WSGI server for a hosted deployment. The current project has not yet been deployed to a remote server.

