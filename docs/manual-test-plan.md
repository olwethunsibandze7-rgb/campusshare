# CampusShare manual test plan

Run these checks in a fresh browser session against the local app. Create two accounts, for example Student A and Student B, and use distinct usernames and email addresses. Record actual outcomes and mark each test after running it. Do not report a test as passed until you have observed the result.

| ID | Area | Steps | Expected result | Actual result / pass? |
| --- | --- | --- | --- | --- |
| T-01 | Registration | Register with a username of at least 3 characters, a valid email, and an 8+ character password. | Account is created and the user is logged in. | To record |
| T-02 | Registration validation | Submit with a username shorter than 3 characters. | Account is not created; a validation message appears. | To record |
| T-03 | Registration validation | Submit with a password shorter than 8 characters. | Account is not created; a validation message appears. | To record |
| T-04 | Duplicate account | Register again with the same username or email. | Duplicate account is rejected with an error message. | To record |
| T-05 | Login | Log in using the correct username and password. | User is logged in and can see signed-in navigation. | To record |
| T-06 | Login | Log in using the correct email and password. | User is logged in. | To record |
| T-07 | Login error | Enter an incorrect password. | Login is rejected with an error message. | To record |
| T-08 | Access control | While logged out, open `/items/new`. | User is redirected to login. | To record |
| T-09 | Create listing | Student A creates an item with valid fields. | Listing is saved and appears in the item shelf. | To record |
| T-10 | Create validation | Submit an item form with no name or no category. | Listing is not saved; an error is shown. | To record |
| T-11 | Search | Search for a word in a listing name. | Matching listing appears. | To record |
| T-12 | Search | Search for a word in a description. | Matching listing appears. | To record |
| T-13 | Category filter | Filter by one category. | Only listings in that category appear. | To record |
| T-14 | Edit owner listing | Student A edits their available item. | Updated fields appear in the listing. | To record |
| T-15 | Edit access control | Student B tries to open Student A's edit URL. | Access is denied. | To record |
| T-16 | Delete owner listing | Student A deletes an item that has never been borrowed. | Listing disappears. | To record |
| T-17 | Delete history rule | Attempt to delete an item with loan history. | Listing is retained and an explanatory message appears. | To record |
| T-18 | Borrow | Student B borrows Student A's available item. | Loan is created with a due date seven days later; item shows unavailable. | To record |
| T-19 | Self-borrow rule | Student A tries to borrow their own item. | Borrow is rejected with an error message. | To record |
| T-20 | Prevent duplicate active loan | While Student B's loan is active, Student A or another account tries to borrow the item. | Second active loan is rejected. | To record |
| T-21 | My loans | Student B opens My loans after borrowing. | Item appears under Borrowed by me with owner, due date, and Active status. | To record |
| T-22 | Owner loan view | Student A opens My loans while the loan is active. | Item appears under Shared by me with borrower, due date, and Active status. | To record |
| T-23 | Return as borrower | Student B marks the loan returned. | Loan is marked Returned and item is available again. | To record |
| T-24 | Return as owner | Start another loan and have Student A mark it returned. | Loan is marked Returned. | To record |
| T-25 | Logout | Click Log out, then open a protected page. | Session ends and protected page asks user to log in. | To record |

## Evidence to collect

For the final report, save screenshots of registration/login, the searchable item shelf, an item listing form, an active loan, and a returned loan. In the results column, record the date, observed message or screen, and Pass/Fail. If a test fails, include the issue and retest result after a fix.

