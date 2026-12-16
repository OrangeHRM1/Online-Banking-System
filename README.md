# Online Banking System — El Tofa7

Educational Flask implementation based on Deliverable 2 and Deliverable 4.

## Features
- Customer registration and login
- Password hashing and role-based access
- Account balance viewing
- Fund transfer with account checks and atomic database transaction
- Transaction history
- Cheque book requests and status tracking
- Employee customer management and request processing
- Administrator role management
- Basic management reports

## Requirements
- Python 3.10+
- pip

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted `Online_Banking_System` folder in VS Code.
3. Open Terminal in VS Code.
4. Create a virtual environment (recommended):
   `python -m venv venv`
5. Activate it:
   `venv\\Scripts\\activate`
6. Install dependencies:
   `pip install -r requirements.txt`
7. Start the app:
   `python app.py`
8. Open `http://127.0.0.1:5000` in your browser.

## Demo accounts
| Role | Username | Password |
|---|---|---|
| Customer | customer | Customer@123 |
| Customer | customer2 | Customer2@123 |\n| Customer | Yassa | yassa22 |\n| Customer | Youseff | pass123 |
| Employee | employee | Employee@123 |
| Administrator | admin | Admin@123 |
| Management | manager | Manager@123 |

Demo customer accounts start with a balance of 5000.00. New registered customers receive a demo account with 1000.00.

## Suggested demonstration
1. Log in as `customer`.
2. Open Accounts and note the account number and balance.
3. Log in as `customer2` in another browser/private window and note the destination account number.
4. Transfer an amount from customer to customer2.
5. Show the updated balances and transaction history.
6. Submit a cheque book request as a customer.
7. Log in as employee and process the request.
8. Log in as admin and demonstrate role management.
9. Log in as manager and show Reports.

## Architecture
- Presentation Layer: `templates/` and `static/style.css`
- Security Layer: `security.py` and authentication/authorization routes in `app.py`
- Business Logic Layer: `services.py`
- Data Layer: `database.py` and `banking.db` (created automatically)

## Important notes
- This is a classroom prototype, not production banking software.
- It does not connect to real banks or payment networks.
- For real deployment, add CSRF protection, HTTPS, rate limiting, audit logging, stronger validation, secure secret management, and professional security review.
- To reset demo data, stop the app and delete `banking.db`; it will be recreated on next run.
