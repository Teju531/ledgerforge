# ledgerforge progect-api
# Phase 1 — Task 1

# Run This Project in 10 Steps

### Step 1: Clone the Repository
```bash
git clone https://github.com/Teju531/ledgerforge.git
cd ledgerforge
```

### Step 2: Create a Virtual Environment
```bash
python -m venv .venv
```

### Step 3: Activate the Virtual Environment
```powershell
.\.venv\Scripts\Activate.ps1
```

After executing  the above 3 steps you should expect the terminal display like
``` bash
(.venv) PS C:\Users\User\Desktop\ledgerforge
```
### Step 4: Install Dependencies
before starting the step 4 you should ceate an requirenments.txt file on your project directory and add following.
"fastapi"
"uvicorn[standard]"
"pytest"
"httpx"
"python-dotenv"
```bash
python -m pip install -r requirements.txt
```

### Step 5: Configure Environment Variables
```powershell
Copy-Item .env.example .env
```

### Step 6: Seed Example Data
this is to create exapmle data
```bash
python -m scripts.seed_example
```

### Step 7: Start the API Server
```bash
python -m uvicorn app.main:app --reload
```

### Step 8: Open API Documentation
Open `http://127.0.0.1:8000/docs` in your browser.

### Step 9: Test the Departments Endpoint
In Swagger UI, select `GET /departments`, click **Try it out**, and then click **Execute**. Verify that 11 departments are returned.

### Step 10: Run Automated Tests
Open a second terminal, activate the virtual environment, and run:
To check the the api_endpoint gives proper data

```bash
python -m pytest
```

Verify that all tests pass.

# Day 2 Task — Database Design and Migrations

## Objective
Set up PostgreSQL using Docker, create database models using SQLAlchemy, define relationships and indexes, and manage database schema changes using Alembic migrations.

## 1. Start PostgreSQL Using Docker

Started the PostgreSQL database using Docker Compose.

```powershell
docker compose up -d
```

Check the running containers:

```powershell
docker compose ps
```

Verify the database connection:

```powershell
docker compose exec db psql -U appuser -d ledgerforge -c "SELECT current_database();"
```

## 2. Configure the Environment

Configured the `.env` file with the application settings and database connection URL.

```dotenv
APP_NAME=LedgerForge API
APP_ENV=development
DATABASE_URL=postgresql+psycopg://appuser:apppassword@localhost:5432/ledgerforge
```

Environment variables are kept outside the source code, and `.env` is excluded from Git using `.gitignore`.

## 3. Create SQLAlchemy Models

Created four database models:

- **Department:** Stores department names, cost centers, and descriptions.
- **Role:** Stores job roles, levels, grades, and annual salary bands.
- **Employee:** Stores employee details, employment information, and manager relationships.
- **Employee Assignment:** Stores employee department, role, manager, and assignment history.

## 4. Define Relationships and Constraints

Implemented primary keys and foreign keys to connect the tables.

- Departments can have multiple roles and employees.
- Employees are linked to their departments and roles.
- Employees can reference another employee as their manager.
- Employee assignments record department, role, and manager changes over time.
- Employee work email is unique to prevent duplicate email addresses.

## 5. Add Database Indexes

Added indexes to support common database lookups.

- Employee employment status
- Employee department
- Employee role
- Employee manager
- Department name and cost center
- Employee assignment relationships and effective dates

## 6. Configure Alembic Migrations

Initialized Alembic to manage database schema changes.

```powershell
python -m alembic init migrations
```

Configured Alembic to load the database URL from `.env` and use SQLAlchemy model metadata.

Generated a migration:

```powershell
python -m alembic revision --autogenerate -m "create ledgerforge tables"
```

Applied the migration:

```powershell
python -m alembic upgrade head
```

After updating the employee model, generated and applied a new migration to synchronize the database schema with the updated model.

## 7. Verify the Database

Check the database tables:

```powershell
docker compose exec db psql -U appuser -d ledgerforge -c "\dt"
```

Inspect the employee table:

```powershell
docker compose exec db psql -U appuser -d ledgerforge -c "\d employees"
```

Check the current Alembic revision:

```powershell
python -m alembic current
```

**Result:** The current database revision was verified as `bc11b7c93383 (head)`.
# Columns have nullable values why?
exit_date and resignation_date can be empty because an employee may still be working.
exit_type and exit_reason can be empty because an employee may not have left the company.
manager_id can be empty when an employee does not have a manager assigned.

## 8. Entity Relationship Diagram

The database contains four main entities connected through primary keys and foreign keys.

The ER diagram represents the relationships between departments, roles, employees, and employee assignments.

![ER_diagram.png](ER_diagram.png)



## 9. Key Learnings

- Running PostgreSQL in Docker without installing the database locally.
- Defining database tables and relationships using SQLAlchemy.
- Using primary keys, foreign keys, unique constraints, and indexes.
- Understanding nullable and non-nullable columns.
- Generating and applying Alembic migrations.
- Verifying database schema and migration status.


# LedgerForge – Task 3: Data Loading and Validation

## Objective
Load company data from CSV files into PostgreSQL safely and verify data consistency.

## What I Completed
- Created a Python CSV loader using Pandas and SQLAlchemy.
- Validated CSV columns and foreign-key references.
- Loaded departments, roles, employees, and employee assignments into PostgreSQL.
- Used a database transaction to safely load the data.
- Verified row counts against the CSV files.
- Ran the loader twice and confirmed there were no duplicate records.
- Ran the official LedgerForge validator and passed all 5 integrity checks.

## Data Loaded

| Table | Records |
|---|---:|
| Departments | 11 |
| Roles | 58 |
| Employees | 745 |
| Employee Assignments | 1,606 |
| **Total** | **2,420** |

## How to Run

Activate the virtual environment and run these commands from the project root.

**1. Load the CSV data**

```powershell
python data/load_csv_data.py
```

**2. Run the official validation checks**

```powershell
cd 04_Validation_Vault
python verify_ledgerforge.py checks
```

## Result
All 2,420 records were loaded successfully, the row counts matched, and all 5 official integrity checks passed.

## Technologies Used
- Python
- Pandas
- SQLAlchemy
- PostgreSQL
- Docker
- Git and GitHub


# LedgerForge – Day 4 Task Summary

## 1. Today's Objective

Build the Employee and Team APIs using FastAPI, connect them to PostgreSQL, and write automated tests.

## 2. Tasks Completed

### Task 1: Employee APIs
- Implemented employee listing.
- Implemented retrieving an employee by ID.
- Implemented creating an employee.
- Implemented updating employee details.
- Implemented deleting an employee.
- Added pagination, search, and department filtering.

### Task 2: Employee Team API
- Created `GET /employees/{employee_id}/team`.
- Used `manager_id` to identify direct reports.
- Returns employees who report directly to a manager.
- Returns `404 Not Found` when the manager does not exist.

### Task 3: Department API
- Created the `/departments` endpoint.
- Retrieved department information from PostgreSQL using SQLAlchemy.
- Sorted departments by `department_id`.

### Task 4: Automated Testing
- Updated `tests/test_api.py`.
- Created 10 API tests.
- Verified successful requests, pagination, search, missing employees, missing managers, and invalid pagination.
- All 10 tests passed.

## 3. Files Created or Updated

- `app/routes/employees.py` – Employee CRUD and team endpoints.
- `app/routes/departments.py` – Department endpoint.
- `app/main.py` – Registered employee and department routers.
- `tests/test_api.py` – Automated API tests.

## 4. Commands Used

### Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Check the project files

```powershell
Get-ChildItem
Get-ChildItem tests
Get-Content tests/test_api.py
```

### Fix the Python import path

Initially, pytest could not find the `app` package.

```powershell
$env:PYTHONPATH = (Get-Location).Path
```

### Verify the application import

```powershell
python -c "import app.main; print('Import successful')"
```

### Run the API tests

```powershell
pytest -v tests/test_api.py
```

### Start the application manually

```powershell
uvicorn app.main:app --reload
```

### Open the API documentation

```text
http://127.0.0.1:8000/docs
```

### Check Git changes

```powershell
git status
```

### Commit the completed work (optional)

```powershell
git add app/routes/employees.py app/routes/departments.py app/main.py tests/test_api.py
git commit -m "Add employee team API and API tests"
```

## 5. Issue Faced: API Request Hanging

### Problem

When requesting an employee through the API, the request sometimes took too long or appeared to hang.

### Cause

The application was experiencing a delay while establishing or reusing a database connection to PostgreSQL.

### Solution

Updated the SQLAlchemy engine configuration in `app/database.py`:

```python
engine = create_engine(
    DATABASE_URL,
    connect_args={"connect_timeout": 5},
    pool_pre_ping=True,
)
```

### Explanation

- `connect_timeout=5` limits the time spent establishing a database connection.
- `pool_pre_ping=True` checks whether a pooled database connection is still alive before using it.

After this change, the employee API request worked successfully.

## 6. Other Issues Faced

### Python Import Error

**Error:** `ModuleNotFoundError: No module named 'app'`

**Solution:** Set `PYTHONPATH` to the project root and verified that Python could import `app.main`.

### Department Test Failure

**Problem:** The department API returned departments in a different order than the test expected.

**Solution:** Sorted departments by `department_id` and updated the test to expect `Executive Office` as the first department.

## 7. Final Result

- Employee CRUD APIs implemented.
- Employee team API implemented.
- Department API available.
- PostgreSQL connection issue addressed.
- Pagination, search, and filtering tested.
- 10 automated tests passing.

## 8. Next Steps

- Separate automated tests from the development database using simulated test data.
- Add further tests for employee creation, updates, and deletion.
- Continue the remaining internship API requirements.

# Task 5: Salary Structure and Revision History APIs

## 1. About the Task

This task adds APIs to view an employee's salary components and salary revision history.

We use **FastAPI, SQLAlchemy, PostgreSQL, and Python Decimal** to manage salary information.

## 2. Salary Tables

We use three main tables:

- **Salary Components:** Stores component details, such as Basic Salary and HRA.
- **Salary Structures:** Stores employee salary components, amounts, and effective dates.
- **Salary Revisions:** Stores salary changes, revision dates, reasons, and previous and new annual salaries.

### How They Are Connected

- A salary structure belongs to an employee.
- Each salary structure refers to a salary component.
- Each salary structure can refer to a salary revision.
- A salary revision records why and when the salary changed.

## 3. API Endpoints

### A. Get Salary Structure

**Endpoint:**

`GET /salary/{employee_id}/structure?effective_date=YYYY-MM-DD`

This API returns the salary components valid for an employee on the requested date.

**Example:**

`GET /salary/EMP-0001/structure?effective_date=2019-01-01`

It returns the components and amounts valid on that date.

### B. Get Salary Revision History

**Endpoint:**

`GET /salary/{employee_id}/history`

This API returns the employee's salary revision history, including revision dates, reasons, and salary changes.

**Example:**

`GET /salary/EMP-0001/history`

It helps us understand when and why an employee's salary changed.

## 4. How to Test the APIs

1. Start the database using Docker:

   ```bash
   docker compose up -d
   ```

2. Activate the Python virtual environment:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Start the FastAPI application using the command configured for your project.

4. Open Swagger:

   `http://localhost:8080/docs`

5. Find the salary endpoints, select **Try it out**, enter the employee ID and date if required, and click **Execute**.

6. Check that the API returns the correct salary information.

## 5. Understanding Potential Overlaps

A **potential overlap** means that two salary records may be valid for the same period when they should represent different versions of the same salary component.

For example:

| Structure  | Effective From | Effective To |
| ---------- | -------------- | ------------ |
| Old salary | 2025-01-01     | 2026-01-31   |
| New salary | 2026-01-01     | NULL         |

These dates overlap because both records cover January 2026.

### How to Fix an Overlap

If the new salary starts on 1 January 2026:

1. Set the old structure's end date to 31 December 2025.
2. Set the new structure's start date to 1 January 2026.
3. Check the dates again.

The old salary ends the day before the raise, and the new salary begins on the effective date.

**Important:** Check overlaps for the same employee and the same component. An employee normally has multiple salary components, such as Basic and HRA, that apply during the same period. These are not automatically errors.

Do not delete records or change dates blindly. Check the employee, component, revision, and original CSV data first.

## 6. Other Salary Data Checks

### Missing Date Ranges

A missing date range means no salary structure covers a date when one should exist.

Check that the previous structure ends on the day before the next structure starts, when the periods are meant to be continuous.

### Invalid Date Ranges

An invalid date range occurs when the end date is earlier than the start date.

For example:

- Start date: 2025-06-01
- End date: 2025-05-31

Correct the dates using the original salary records before loading the data.

### Missing References

A salary structure must reference an existing employee, salary component, and revision.

Check that the IDs in the CSV files exist in the corresponding database tables before loading the data.

## 7. Salary Date Boundaries

Suppose a raise becomes effective on 1 January 2026.

- **31 December 2025:** The old salary applies.
- **1 January 2026:** The new salary applies.

The date conditions must include the first and last valid days of a salary period.

This prevents the API from returning the wrong salary because of incorrect date conditions.

## 8. Testing

Run the tests using:

```bash
python -m pytest tests/ -v
```

The tests check the APIs, salary structure retrieval, revision history, invalid salary values, unknown employees, and date boundaries.

The recorded test run completed with **15 tests passed**.

## 10. Conclusion

Task 5 provides APIs to view an employee's salary components for a particular date and to view the employee's salary revision history.

Correct effective dates, valid references, and boundary tests help ensure the API returns the correct salary information.


# Task 6 — Attendance and Leave Management API

## 1. Project Overview

LedgerForge is a backend API built using **Python, FastAPI, SQLAlchemy, and PostgreSQL**. This task focuses on importing attendance and leave data, generating monthly attendance summaries, and managing employee leave requests.

## 2. Objectives

- Import attendance, leave, leave-balance, leave-type, and holiday data from CSV files.
- Generate monthly attendance summaries.
- Handle missing checkout records safely.
- Implement leave application, approval, and rejection.
- Validate leave balances before approving requests.
- Count leave days while considering weekends and holidays.
- Verify results against the original CSV data.

## 3. Technologies Used

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- Pydantic
- Pytest
- CSV files

## 4. Data Import

The following CSV datasets were imported into the database:

- `attendance.csv`
- `leave_types.csv`
- `leave_requests.csv`
- `leave_balances.csv`
- `holidays.csv`

The import script is located at:

`data/load_attendance_leave.py`

Imported records:

| Dataset | Records |
|---|---:|
| Attendance | 150,155 |
| Leave types | 6 |
| Leave requests | 3,441 |
| Leave balances | 441 |
| Holidays | 19 |

## 5. Monthly Attendance Summary

The monthly summary service is implemented in:

`app/services/attendance_service.py`

The summary includes:

- Days present
- Work-from-home days
- Absent days
- Late days
- Overtime hours

The summary can be requested for an employee and a month in `YYYY-MM` format.

## 6. Missing Checkout Rule

Attendance records marked `MISSING_CHECKOUT` are retained in the database.

The attendance day is counted according to its recorded attendance status. However, overtime from a record with a missing checkout is excluded until the checkout information is verified.

This prevents unverified overtime from being included in the monthly summary.

## 7. Leave Management

Leave functionality is implemented in:

- `app/services/leave_service.py`
- `app/routes/leaves.py`
- `app/schemas/leave.py`

The API supports:

- Applying for leave
- Viewing a leave request
- Listing leave requests
- Approving leave
- Rejecting leave
- Updating leave balances when applicable

### Leave Balance Validation

CL (Casual Leave), SL (Sick Leave), and EL (Earned Leave) balances are checked before approval.

If the requested leave exceeds the available balance, the API rejects the approval and does not deduct the leave balance.

Rejected requests do not deduct the employee's paid-leave balance.

### Working-Day Calculation

For leave types using working-day calculation, Saturdays, Sundays, and dates listed in the holiday table are excluded.

LOP (Loss of Pay) is counted using calendar days according to the current dataset policy.

## 8. Testing and Verification

The project was tested using Pytest.

**Latest reported test result: 21 tests passed.**

Additional manual verification included:

- Comparing monthly attendance summaries for three employees against the April 2025 attendance CSV.
- Checking working-day calculations against weekends and holidays.
- Applying and approving a one-day Casual Leave request.
- Checking that insufficient leave balance prevents approval.
- Checking leave rejection and pending-balance handling.

## 9. Running the Project

Activate the virtual environment in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies if required:

```powershell
pip install -r requirements.txt
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

Open the interactive API documentation:

`http://127.0.0.1:8000/docs`

Run the tests:

```powershell
python -m pytest tests/ -v
```

Run the data import script when an import is required:

```powershell
python data/load_attendance_leave.py
```

**Note:** The import script reloads the five attendance and leave datasets. Do not rerun it casually after making manual changes to those tables.

## 10. Conclusion

This task added attendance summaries and leave-management functionality to LedgerForge. CSV data was imported, attendance results were checked against the source data, leave balance validation was tested, and the automated test suite reported 21 passing tests.


### Attendance Summary and Missing Checkouts

The `monthly_summary()` service calculates an employee's monthly present days, work-from-home days, absent days, late days, and overtime hours.

**Missing checkout rule (`MISSING_CHECKOUT`):**
- Keep the attendance record in the database.
- Count the day according to its recorded attendance status.
- Exclude overtime from that record until the checkout time has been verified and corrected.
- Do not assume a full working day or calculate extra overtime from an unverified checkout.

Half-day unpaid absences count as 0.5 absent days. Paid leave and unpaid leave are not included in present-day or absent-day totals.

**Verification:** The monthly summary for `EMP-0002` in April 2025 was compared with `attendance.csv`. All five summary metrics and the total of 20 records matched.

# Task 7 

TASK 7 — PAYROLL CALCULATION ENGINE

OVERVIEW

Built a payroll calculation engine that calculates employee salaries, deductions, and net pay. Compared the calculated results against the reference payroll data, identified mismatches, and refined the calculation rules until the results matched.

WHAT I ACHIEVED

1. Accurate Payroll Calculations
- Implemented calculations for earned fixed pay, loss of pay (LOP), overtime, and variable pay.
- Calculated employee PF, ESI, professional tax, TDS, and other deductions.
- Calculated total deductions, net salary, and employer cost.

2. Reference Data Validation
- Compared the calculated payroll output against 7,340 reference payroll records.
- Matched records using payroll run ID and employee ID.
- Investigated mismatches and corrected differences in salary proration, tax calculations, ESI eligibility, and overtime eligibility.

3. Improved Matching Accuracy
- Started with an initial match rate of approximately 71.61%.
- Improved accuracy gradually by comparing results, identifying calculation differences, and correcting the relevant rules.
- Achieved a final match rate of 100%, with all 7,340 rows matching within the verifier's one-paisa tolerance.

4. Financial Precision
- Used Python's Decimal for monetary calculations.
- Applied ROUND_HALF_UP for rounding amounts to two decimal places.
- Preserved precision during intermediate calculations to avoid rounding discrepancies.

5. Automated Testing
- Ran the automated test suite successfully.
- Achieved 40 passing tests.

FINAL RESULT

The payroll calculation engine achieved a 100% match rate across all 7,340 reference payroll records, exceeding the required 99% target. The final verification confirmed that every row matched within the one-paisa tolerance.

## Payroll Mismatch Analysis and Resolution

The mismatch was not caused by a single calculation error. Several payroll rules in our implementation differed slightly from the reference calculations. I compared our calculated results against the reference payroll data, grouped the mismatches, identified the underlying causes, and corrected the calculation logic step by step.

### 1. Issues identified and fixed

- **Earned fixed pay:** Initially, I prorated the monthly fixed gross as a single amount. The reference prorates and rounds individual salary components before summing them. Updating our calculation to follow this approach resolved small gross-pay differences.

- **TDS calculation:** This caused the largest deduction and net-pay mismatches. The reference calculates regular tax using the full monthly fixed pay, prorates it according to payable days, and adds the annual tax increase associated with variable pay. We also retained full precision during intermediate calculations and rounded at the appropriate final stage to avoid one-paisa differences.

- **ESI eligibility:** Some permanent employees had an `esi_applicable` flag set to `N`, but the reference still included ESI for those employees. We updated the runner to follow the reference's treatment while preserving exemptions for fixed-term employees.

- **Overtime eligibility:** Overtime eligibility must be determined using the role recorded on each payroll row, because an employee's role can change over time. We updated the logic to use the payroll-row role rather than relying solely on the employee's current role.

### 2. Gradual improvement in matching accuracy

I did not achieve the final result in one attempt. Each comparison with the reference data helped us identify another difference and improve the calculation rules.

| Stage                                  | Exact matches |  Match rate |
| -------------------------------------- | ------------: | ----------: |
| Initial implementation                 | 5,254 / 7,340 |      71.61% |
| After TDS formula changes              | 5,634 / 7,340 |      76.76% |
| After payable-days correction          | 5,730 / 7,340 |      78.07% |
| After further payroll rule corrections | 6,686 / 7,340 |      91.09% |
| Final verified result                  | 7,340 / 7,340 | **100.00%** |

The match rate increased progressively because we used the mismatches as evidence to locate differences in the implementation, corrected the relevant rules, regenerated the payroll output, and reran the verifier.

### 3. Final result

The final verification confirmed that all **7,340 expected payroll rows** matched the reference within the verifier's one-paisa tolerance, achieving a **100% match rate** and exceeding the required 99% target.

This process demonstrated the importance of comparing calculated outputs against reference data, investigating mismatches by category, preserving precision during financial calculations, and validating every change with automated tests.

Task 7: Payroll Calculation Engine — Completed.

# Task 8 — Payslip API and PDF Generation

## Objective
Create an API endpoint to retrieve an employee's payslip and generate a PDF version of the payslip.

## Features Implemented
1. Created an API endpoint to access payslip information.
2. Generated a PDF file containing the employee's payslip details.
3. Implemented role-based access control to protect payslip information.
4. Employees can access only their own payslips.
5. HR can access payslips for employees they are authorized to manage.
6. The owner can access payslip information according to their permissions.

## Expected Outcome
Employees can securely view and download their own payslips as PDF files. HR and the owner can access payslip information according to their assigned permissions.

---

# Task 9 — Accounting Ledger and Journal Entries

## Objective
Implement the accounting ledger functionality to record payroll transactions, enforce debit and credit balance rules, and protect posted journal entries from modification.

## Features Implemented
1. Loaded the chart of accounts and used account codes to identify accounting categories.
2. Implemented journal entry creation with debit and credit validation.
3. Rejected unbalanced journal entries with a validation error.
4. Made posted journal entries read-only to prevent unauthorized changes.
5. Implemented reversing journal entries to correct posted transactions while preserving the original records.
6. Implemented account balance calculation up to a specified date.
7. Recorded payroll expenses and employer contributions using the appropriate employer-cost accounts (5001–5005).
8. Exported ledger and payroll data to CSV files for validation.

## Validation and Testing
- Verified that journal entries have equal total debits and credits.
- Tested that unbalanced journal entries are rejected.
- Tested that posted journal entries cannot be edited.
- Tested reversal functionality and duplicate-reversal prevention.
- Tested account balance calculations.
- Ran the ledger data validator and verified all five checks passed.
- Ran the automated test suite successfully: 52 tests passed.

## Accounting Rule
Every journal entry must have equal total debits and credits. Once a journal entry is posted, it must not be edited or deleted. If a correction is required, a reversing journal entry must be created, followed by a corrected entry when necessary.

## Example Journal Entry
A sample payroll journal entry was printed from the database, showing the journal entry ID, date, description, account codes, account names, debit amounts, credit amounts, and totals.

The ledger is balanced when the total debit amount equals the total credit amount.

## Task 10: Clients, Invoices and Payments

### Overview
Implemented client management, invoice creation, GST calculation, payment recording, and receivables tracking in LedgerForge. Every posted invoice and recorded payment generates a corresponding journal entry in the accounting ledger.

### Features Implemented

1. **Client Management**
   - Created a Client model to store client names, email addresses, phone numbers, GSTIN, and addresses.
   - Added database tables using Alembic migrations.

2. **Invoice Management**
   - Created Invoice and InvoiceItem models.
   - Implemented invoice totals, subtotal, GST, and final amount calculations.
   - Supported invoice statuses: Draft, Sent, Partially Paid, Paid, Overdue, and Cancelled.
   - Draft and cancelled invoices are not posted to the ledger.
   - Cancelling a posted invoice without payments creates a reversing journal entry to preserve the audit trail.

3. **Ledger Integration**
   - Posting an invoice debits Accounts Receivable (1100) and credits the appropriate income account and GST Output Payable (2200).
   - Recording a payment debits the bank account (1001) and credits Accounts Receivable (1100).
   - Journal entries are created using the existing ledger service.

4. **Payment Management**
   - Created an InvoicePayment model to record payment dates, amounts, bank accounts, references, and associated journal entries.
   - Implemented payment validation to reject invalid payments and overpayments.
   - Updated invoice payment totals and statuses after recording payments.

5. **Receivables Tracking**
   - Implemented a receivables list showing each client's outstanding invoices.
   - Displays client name, invoice ID, due date, invoice total, amount paid, and remaining balance.
   - Calculates the outstanding balance as:

     `Outstanding Balance = Invoice Total - Amount Paid`

   - Excludes draft and cancelled invoices from receivables.

### Testing and Verification

- Verified that invoice posting creates balanced journal entries.
- Tested GST calculations and invoice status updates.
- Verified that draft and cancelled invoices cannot be posted.
- Tested partial payments and overpayment rejection.
- Tested receivables tracking using three test clients.

### Receivables Test Results

| Client | Invoice Total | Amount Paid | Outstanding |
|---|---:|---:|---:|
| Test Client One | ₹1,180.00 | ₹500.00 | ₹680.00 |
| Test Client Two | ₹2,360.00 | ₹0.00 | ₹2,360.00 |
| Test Client Three | ₹3,540.00 | ₹0.00 | ₹3,540.00 |
| **Total** | **₹7,080.00** | **₹500.00** | **₹6,580.00** |

The receivables test confirmed that the total outstanding balance was ₹6,580.00 after recording a ₹500.00 payment.

### Outcome

Task 10 establishes the invoice-to-payment workflow and integrates invoice and payment transactions with the existing accounting ledger. It also provides receivables tracking to identify unpaid and partially paid customer invoices.

# LedgerForge – Task 11 & Task 12

## Project Overview

LedgerForge is a payroll and accounting management system built with Python, SQLAlchemy, and PostgreSQL. It manages payroll processing, accounting transactions, journal entries, vendor expenses, and the integration between payroll and the accounting ledger.

This documentation covers Task 11 (Accounting Ledger and Expense Management) and Task 12 (Payroll Lifecycle and Accounting Integration).

---

# Task 11 – Accounting Ledger and Expense Management

## Objective

Implement an accounting ledger that maintains financial transactions using a chart of accounts, balanced journal entries, account balances, and reversal entries. Integrate payroll and vendor expense transactions with the accounting system.

## Features Implemented

### 1. Chart of Accounts

- Created and maintained the chart of accounts.
- Organized accounts into appropriate categories, including assets, liabilities, expenses, and other accounting accounts.
- Added account mappings for payroll and vendor expense transactions.

### 2. Journal Entries

- Implemented journal entry creation using debit and credit lines.
- Added validation to ensure total debits equal total credits.
- Prevented unbalanced journal entries from being posted.
- Made posted journal entries read-only.
- Implemented reversal entries to correct previously posted transactions.

### 3. Account Balances

- Implemented account balance calculation using posted journal transactions.
- Supported balance calculations up to a specified date.

### 4. Payroll Accounting Integration

Payroll expenses are posted to the appropriate employer-cost accounts:

| Account Code | Description |
|---|---|
| 5001 | Earned Fixed Pay |
| 5002 | Overtime |
| 5003 | Variable Pay |
| 5004 | Employer PF |
| 5005 | Employer ESI |

### 5. Vendor and Expense Management

Implemented vendor and expense management using the supplied CSV data.

- Loaded 30 vendors.
- Loaded 501 expense records.
- Supported paid and unpaid expense records.
- Implemented expense approval and accounting journal posting.
- Implemented payment accounting using Accounts Payable and Bank accounts.
- Reused the ledger journal-entry and reversal services.
- Added duplicate vendor and bill-reference validation.

### 6. Accounting Workflow

**Expense approval:**
- Debit the relevant expense account.
- Debit GST Input Credit, where applicable.
- Credit Accounts Payable.

**Expense payment:**
- Debit Accounts Payable.
- Credit Bank.

### 7. Data Import

- Imported 2,524 journal entries.
- Imported 6,784 journal lines.
- Used the supplied historical accounting data.

## Main Implementation Files

- `app/models/` – Database models.
- `app/models/journal_entry.py` – Journal entry model.
- `app/models/journal_line.py` – Journal line model.
- `app/services/ledger_service.py` – Ledger operations and journal posting.
- `app/services/invoice_service.py` – Vendor expense and invoice workflow.

---

# Task 12 – Payroll Lifecycle and Accounting Integration

<badge color="success">COMPLETED</badge>

## Objective

Implement a complete payroll lifecycle that processes payroll for employees, supports approval and payment, integrates approved payroll with the accounting ledger, prevents duplicate transactions, and supports payroll reversals.

## Features Implemented

### 1. Payroll Lifecycle

Implemented the following payroll workflow:

**Draft → Processed → Approved → Paid**

- Draft: Payroll run is created.
- Processed: Payroll calculations are completed for employees.
- Approved: Payroll is approved and its accounting journal entry is posted.
- Paid: Payment status is recorded.
- Reversed: An approved or paid payroll run can be reversed through an accounting reversal entry.

### 2. Payroll Processing

- Integrated the existing Task 7 payroll calculation engine.
- Processed payroll for all employees in a payroll run.
- Generated individual payroll items.
- Calculated gross pay, deductions, net pay, employer contributions, and employer cost.
- Maintained existing payroll calculation rules.

### 3. Payroll Approval and Accounting Integration

- Implemented payroll approval.
- Automatically generated a journal entry when payroll was approved.
- Posted payroll expenses to employer-cost accounts 5001–5005.
- Posted employee liabilities to the appropriate liability accounts.
- Stored the generated journal entry ID in the payroll run.
- Ensured journal entries are balanced before posting.

### 4. Idempotency

Implemented duplicate-operation protection.

- Prevented payroll processing from creating duplicate payroll items.
- Prevented repeated approval from creating duplicate journal entries.
- Prevented duplicate payment and reversal operations.
- Used database transaction handling to protect payroll and accounting data.

### 5. Atomic Transactions and Error Handling

- Used database transactions for payroll approval and journal posting.
- Ensured failed journal posting does not leave partial journal lines.
- Prevented partially approved payroll runs.
- Ensured failed approval does not save a journal entry ID.
- Kept the payroll run in PROCESSED status when approval fails, allowing it to be retried.

### 6. Payroll Payment

- Implemented the transition from APPROVED to PAID.
- Recorded payment date and payment timestamp.
- Prevented invalid payment status transitions.

### 7. Payroll Reversal

- Implemented payroll reversal for approved or paid payroll runs.
- Generated a reversal journal entry with opposite debit and credit amounts.
- Linked the reversal entry to the original journal entry.
- Updated the payroll run status to REVERSED.
- Prevented duplicate reversal operations.

### 8. Historical Payroll Reconciliation

- Processed and reconciled 18 historical payroll months.
- Generated a payroll export containing 7,340 payroll records.
- Compared exported employer costs against the accounting ledger.
- Preserved stored historical payroll amounts to ensure accurate reconciliation.

**Check 2 Results:**

| Verification | Result |
|---|---:|
| Export rows | 7,340 |
| Historical payroll runs checked | 18 |
| Passed | 18 |
| Failed | 0 |
| Maximum difference | ₹0.00 |

**Check 2: PASSED**

All 18 historical payroll runs matched their corresponding ledger expense totals exactly.

## Main Implementation Files

- `app/services/payroll_lifecycle_service.py` – Payroll lifecycle, processing, approval, payment, and reversal.
- `app/services/ledger_service.py` – Journal posting and reversal operations.
- `app/services/payroll_calculator.py` – Existing payroll calculation engine.
- `scripts/run_payroll.py` – Historical payroll export.
- `scripts/check_payroll_export.py` – Payroll export reconciliation.

## Testing and Verification

Automated tests were executed for payroll lifecycle and ledger functionality.

| Test Suite | Result |
|---|---:|
| Payroll lifecycle and ledger tests | 13 passed |
| Complete test suite | 82 passed |
| Historical reconciliation | 18/18 passed |

Additional verification covered:
- Payroll processing.
- Payroll approval and journal posting.
- Approval idempotency.
- Processing idempotency.
- Payment status transition.
- Payroll reversal.
- Failed approval rollback.
- Balanced journal entries.
- Historical payroll-to-ledger reconciliation.

---

# Final Project Status

| Task | Description | Status |
|---|---|---|
| Task 11 | Accounting Ledger and Expense Management | Completed |
| Task 12 | Payroll Lifecycle and Accounting Integration | Completed |

## Task 12 Completion Summary

Task 12 has been successfully completed. The payroll lifecycle is implemented from draft through processing, approval, and payment, with accounting journal integration and reversal support.

All 82 automated tests pass, and the historical payroll export reconciliation successfully matches all 18 payroll runs with zero difference.

**Final Status: Task 11 and Task 12 Completed.**

# Task 13 – Authentication and Role-Based Access Control

## Objective

Implement secure authentication and role-based access control (RBAC) in LedgerForge to ensure that users can access only the resources and operations permitted by their roles.

## Work Completed

### 1. User Management
- Created the `users` table in PostgreSQL.
- Loaded 745 demo user accounts from the existing users CSV file.
- Implemented password hashing using Argon2.
- Passwords are never stored as plaintext.
- Maintained user roles and account activation status.

### 2. JWT Authentication
- Implemented `POST /auth/login`.
- Validates username and password.
- Generates a JWT access token after successful authentication.
- Token expiration is set to 30 minutes.
- Inactive users cannot log in.

### 3. Role-Based Authorization
- Created a reusable `require_roles()` dependency.
- Validates user roles before allowing access to protected endpoints.
- Returns `401 Unauthorized` for missing or invalid authentication tokens.
- Returns `403 Forbidden` when a user does not have the required permissions.
- Checks account activation status on authenticated requests.

### 4. API Route Protection

Protected employee, salary, payslip, leave, and department endpoints using authentication and role-based authorization.

## Role Permissions

| API Endpoint | EMPLOYEE | HR | ADMIN |
|---|---|---|---|
| GET /employees/ | No | Yes | Yes |
| GET /employees/{employee_id} | Own only | Yes | Yes |
| GET /employees/{employee_id}/team | No | Yes | Yes |
| POST /employees/ | No | Yes | Yes |
| PATCH /employees/{employee_id} | No | Yes | Yes |
| DELETE /employees/{employee_id} | No | No | Yes |
| GET /salary/{employee_id}/structure | Own only | Yes | Yes |
| GET /salary/{employee_id}/history | Own only | Yes | Yes |
| GET /payslips/{employee_id}/{run_id} | Own only | Yes | Yes |
| GET /payslips/{employee_id}/{run_id}/pdf | Own only | Yes | Yes |
| POST /leaves/ | Own only | Yes | Yes |
| GET /leaves/ | Own only | Yes | Yes |
| GET /leaves/{request_id} | Own only | Yes | Yes |
| Leave approval/rejection | No | Yes | Yes |
| GET /departments | Yes | Yes | Yes |

### Public Endpoints

| Endpoint | Access |
|---|---|
| POST /auth/login | Public |
| GET /health | Public |

## 5. Employee Data Protection

- Employees can view only their own employee information.
- Employees can access only their own salary structure and salary history.
- Employees can view and download only their own payslips.
- Employees cannot access another employee's payslip by changing the employee ID in the API request.
- HR and ADMIN users can access other employees' permitted records.

## 6. Security Testing

Implemented automated tests to verify authentication and authorization.

| Test Scenario | Expected Result | Status |
|---|---|---|
| Missing token on protected endpoints | 401 Unauthorized | PASS |
| Employee accesses HR/Admin-only endpoint | 403 Forbidden | PASS |
| Employee accesses another employee's payslip | 403 Forbidden | PASS |
| Employee accesses own payslip | 200 OK when record exists | PASS |
| HR accesses another employee's payslip | 200 OK when record exists | PASS |
| Inactive user uses a valid JWT | 403 Forbidden | PASS |

### Test Execution Commands

Run the complete test suite:

```bash
python -m pytest -v
```

Run authentication security tests:

```bash
python -m pytest tests/test_auth_security.py -v
```

Run payslip access tests:

```bash
python -m pytest tests/test_payslip_access.py -v
```

### Test Results

- Previous complete test suite: 78 passed.
- Additional authentication security tests: 6 passed.
- No test failures in the latest security test run.

## 7. Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- PyJWT
- Argon2 password hashing
- Pytest
- Docker Compose

## Final Outcome

Successfully implemented JWT-based authentication and role-based authorization in LedgerForge.

The system supports three roles: EMPLOYEE, HR, and ADMIN. Protected API endpoints enforce role permissions, employee-specific data access, and account activation checks.

**Task 13: Authentication and Role-Based Access Control – Completed.**

# Task 14 – Configurable Payroll Taxation and Statutory Reports

## Objective

Implement configurable payroll tax calculations by storing tax slabs and statutory rates in database tables. Provide Admin-only tax slab updates and generate monthly PF, ESI and TDS reports with verified totals.

## 1. Identify Existing Tax Calculations and Move Fixed Values into Database Tables

Reviewed the Task 7 payroll calculation engine and moved configurable tax and statutory values into database tables.

**Database tables created:**

- `tax_slabs` – Stores income ranges and applicable tax rates.
- `tax_parameters` – Stores standard deduction, rebate threshold and cess percentage.
- `statutory_rates` – Stores PF and ESI rates and limits.
- `payroll_parameters` – Stores professional tax and overtime configuration.

Sample configuration data was loaded for FY2025-26 and FY2026-27.

The payroll calculation engine now loads configuration values from the database instead of relying on fixed values in the calculation code.

## 2. Implement Annual Taxable Income and Monthly TDS Calculation

Implemented configurable income tax calculation using the following steps:

1. Calculate annualized taxable income.
2. Apply the standard deduction.
3. Calculate income tax using progressive tax slabs.
4. Apply the applicable rebate.
5. Calculate health and education cess.
6. Divide the annual tax liability by 12 to calculate monthly TDS.

The calculation uses Python `Decimal` for monetary precision.

## 3. Create Admin-Only Tax Slab Update API

Implemented tax slab management APIs with role-based access control.

**API Endpoints:**

| Method | Endpoint | Access |
|---|---|---|
| GET | `/tax/slabs` | Admin, HR |
| PATCH | `/tax/slabs/{slab_id}` | Admin only |

**Security verification:**

- HR users attempting to update tax slabs receive `403 Forbidden`.
- Admin users can successfully update tax slabs.
- Tax slab updates are validated to prevent invalid ranges and overlapping active slabs.

## 4. Verify Tax Slab Changes Affect Payroll Calculations

Temporarily changed the tax rate for slab ID 9 from 5% to 6% for FY2026-27.

Used the same payroll inputs for employee `EMP-0002` from payroll run `PR-2026-10` to compare the two tax configurations.

**Before and After Tax Calculation:**

| Tax Slab Rate | Monthly TDS |
|---|---:|
| 5% | ₹14,449.07 |
| 6% | ₹14,795.73 |
| Difference | ₹346.66 |

The comparison confirmed that changing the tax slab affects the calculated monthly TDS.

The original 5% tax rate was restored after testing.

**Note:** This was a calculation-level comparison using identical employee inputs and two in-memory configurations. A full payroll rerun was not performed because the existing payroll runs were already finalized. Historical payroll records were not overwritten.

Verified that the saved October payroll TDS for `EMP-0002` remained unchanged at ₹14,449.07.

## 5. Implement Monthly PF, ESI and TDS Reports

Created statutory reporting APIs to retrieve payroll deductions and contributions from finalized payroll records.

**API Endpoints:**

| Method | Endpoint | Description |
|---|---|---|
| GET | `/reports/pf/{run_id}` | Employee and employer PF report |
| GET | `/reports/esi/{run_id}` | Employee and employer ESI report |
| GET | `/reports/tds/{run_id}` | Employee TDS report |

Reports retrieve saved payroll values instead of recalculating historical payroll data.

Access is restricted to authorized HR and Admin roles.

## 6. Verify Statutory Report Totals Against Payroll Data

Compared the statutory report results against PostgreSQL aggregate values for payroll run `PR-2025-10`.

**Reconciliation Results:**

| Metric | Verified Total |
|---|---:|
| Employee Count | 403 |
| Employee PF | ₹6,49,206.89 |
| Employer PF | ₹0.00 |
| Employee ESI | ₹1,276.89 |
| Employer ESI | ₹0.00 |
| Total TDS | ₹40,44,689.71 |

All report totals matched the corresponding payroll database totals.

Employer PF and ESI were zero in the historical payroll records, and the reports reflected the stored values accurately.

## Tax Regime Support

The supplied project data contains sample tax slabs for the NEW tax regime.

OLD tax regime slab data was not provided. Therefore, OLD regime calculations have not been configured or verified.

The database structure supports adding regime-specific tax slabs when the required data becomes available.

The currently loaded tax rates are sample training values and have not been independently verified as official government tax rates.

## Technologies Used

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic
- Alembic
- Pytest
- Decimal-based monetary calculations

## Task 14 Completion Summary

- Implemented database-driven tax and statutory configurations.
- Implemented annual tax calculation and monthly TDS calculation.
- Created Admin-only tax slab update functionality.
- Verified role-based access restrictions.
- Verified tax calculation changes using before-and-after comparisons.
- Restored the original tax slab after testing.
- Confirmed historical payroll records remained unchanged.
- Implemented PF, ESI and TDS reporting APIs.
- Reconciled statutory report totals against PostgreSQL payroll records.

**Task 14: Configurable Payroll Taxation and Statutory Reporting – Implementation and verification completed, with full payroll rerun and OLD regime support remaining limitations.**

# Task 15 – Financial Reports

## 1. Objective

Implement financial reporting functionality in LedgerForge to generate:

- Trial Balance
- Profit and Loss Statement (P&L)
- Balance Sheet

The reports are generated dynamically from posted accounting transactions stored in the database. They support date-based filtering and avoid double-counting group accounts.

## 2. Database Tables Used

The financial reports use the following existing database tables.

| Table | Purpose |
|---|---|
| `chart_of_accounts` | Stores account codes, names, account types, normal balances, parent accounts, and group-account information. |
| `journal_entries` | Stores journal entry headers, entry dates, and posting status. |
| `journal_lines` | Stores individual debit and credit transactions against accounts. |
| `departments` | Provides department information for department-wise financial reporting where applicable. |

### Important Fields

**chart_of_accounts**

| Field | Description |
|---|---|
| `account_code` | Unique account code |
| `account_name` | Account name |
| `account_type` | ASSET, LIABILITY, EQUITY, INCOME, or EXPENSE |
| `normal_balance` | DEBIT or CREDIT |
| `parent_code` | Parent account reference |
| `is_group` | Identifies group and posting accounts |
| `is_active` | Indicates whether an account is active |

**journal_entries**

| Field | Description |
|---|---|
| `entry_id` | Journal entry identifier |
| `entry_date` | Transaction date |
| `status` | Entry status, such as DRAFT, POSTED, or REVERSED |

**journal_lines**

| Field | Description |
|---|---|
| `line_id` | Journal line identifier |
| `entry_id` | Related journal entry |
| `account_code` | Account affected |
| `debit` | Debit amount |
| `credit` | Credit amount |
| `cost_center_department_id` | Associated department, when applicable |

## 3. Financial Reports Implemented

### 3.1 Trial Balance

The Trial Balance displays the debit and credit balances of individual posting accounts for a selected date range.

**Calculation:**

- Debit balance = Total Debit − Total Credit
- Credit balance = Total Credit − Total Debit

The report:
- Includes posted journal entries within the selected date range.
- Includes active posting accounts only.
- Excludes group accounts to prevent double-counting.
- Displays total debit, total credit, and the difference.

**Verification result:**

| Metric | Result |
|---|---:|
| Accounts exported | 42 |
| Total Debit | 5,298,104,813.57 |
| Total Credit | 5,298,104,813.57 |
| Difference | 0.00 |
| Verifier mismatches | 0 |

### 3.2 Profit and Loss Statement

The P&L report calculates income, expenses, and net profit for a selected date range.

**Calculation:**

`Net Profit = Total Income − Total Expenses`

The report:
- Reads income and expense transactions from posted journal entries.
- Excludes group accounts.
- Supports an optional department filter.
- Calculates financial results dynamically from database transactions.

**Official reference verification:**

| Metric | Amount |
|---|---:|
| Total Income | 1,260,930,052.00 |
| Total Expenses | 1,036,246,464.42 |
| Net Profit | 224,683,587.58 |

The calculated P&L values matched the official reference figures.

### 3.3 Balance Sheet

The Balance Sheet displays the financial position of the business as of a selected date.

**Accounting Equation:**

`Assets = Liabilities + Equity + Current Profit`

The report:
- Calculates asset balances.
- Calculates liability balances.
- Calculates equity balances.
- Includes current profit from income and expenses.
- Handles contra-asset accounts such as accumulated depreciation correctly.
- Excludes group accounts from report totals.

**Verified Balance Sheet:**

| Component | Amount |
|---|---:|
| Total Assets | 463,762,958.65 |
| Total Liabilities | 77,499,607.07 |
| Total Equity | 161,579,764.00 |
| Current Profit | 224,683,587.58 |
| Balance Difference | 0.00 |

The accounting equation was verified successfully.

## 4. API Endpoints

Three financial reporting endpoints were implemented.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/reports/trial-balance` | Generate Trial Balance for a selected date range. |
| GET | `/reports/profit-loss` | Generate P&L for a selected date range, with optional department filtering. |
| GET | `/reports/balance-sheet` | Generate Balance Sheet as of a selected date. |

### Example API Requests

**Trial Balance**

`GET /reports/trial-balance?start_date=2025-04-01&end_date=2026-09-30`

**Profit and Loss**

`GET /reports/profit-loss?start_date=2025-04-01&end_date=2026-09-30`

**Balance Sheet**

`GET /reports/balance-sheet?as_of_date=2026-09-30`

## 5. CSV Export and Verification

The Trial Balance was exported to:

`data/ledger_export/trial_balance.csv`

The export contains:

| Column | Description |
|---|---|
| `account_code` | Account identifier |
| `debit` | Debit balance |
| `credit` | Credit balance |

The official validation script was used to compare the exported Trial Balance against the reference data.

**Command:**

```powershell
python .\04_Validation_Vault\verify_ledgerforge.py trial-balance .\data\ledger_export\trial_balance.csv --data .\data\csv
```

**Result:**

- Accounts compared: 42
- Mismatched accounts: 0
- Verification: PASSED

## 6. Automated Tests

Created:

`tests/test_financial_reports.py`

The following tests were implemented:

| Test | Purpose |
|---|---|
| `test_trial_balance_report` | Verifies account balances and debit-credit equality. |
| `test_profit_loss_report` | Verifies income, expenses, and net profit calculations. |
| `test_balance_sheet_report` | Verifies assets, liabilities, equity, current profit, and contra-asset treatment. |

The tests use sample accounting transactions and expected results to validate report calculations.

**Run financial report tests:**

```powershell
python -m pytest tests/test_financial_reports.py -v
```

**Result:** 3 passed.

**Run the complete test suite:**

```powershell
python -m pytest -v
```

**Result:** 87 passed.

## 7. Important Accounting Rules

1. Only posted journal entries are included in financial calculations.
2. Group accounts are excluded from report totals to prevent double-counting.
3. Only active posting accounts are included.
4. Date filters determine which transactions are included.
5. Debit and credit balances are calculated using account classifications.
6. Contra-asset accounts, such as accumulated depreciation, reduce total assets.
7. Current profit is included in the Balance Sheet accounting equation.
8. Financial report values are calculated from database transactions rather than hardcoded reference figures.

## 8. Files Added or Updated

| File | Purpose |
|---|---|
| `app/services/financial_reports_service.py` | Contains financial report calculations. |
| `app/routes/financial_reports.py` | Defines the three financial report API endpoints. |
| `app/main.py` | Registers the financial reports router. |
| `tests/test_financial_reports.py` | Contains automated tests for the three reports. |
| `scripts/export_trial_balance.py` | Exports Trial Balance data to CSV. |
| `data/ledger_export/trial_balance.csv` | Generated Trial Balance export. |

## 9. Final Task 15 Results

| Requirement | Result |
|---|---|
| Official financial figures reviewed | Completed |
| Trial Balance implemented | Completed |
| Profit and Loss implemented | Completed |
| Balance Sheet implemented | Completed |
| Group account double-counting prevented | Completed |
| Trial Balance CSV exported | Completed |
| Trial Balance verifier | Passed – 0 mismatches |
| Accounting equation | Balanced |
| Three API endpoints | Implemented |
| Three financial report tests | Passed |
| Full test suite | 87 passed |

## 10. Conclusion

Task 15 successfully implemented the Trial Balance, Profit and Loss Statement, and Balance Sheet reports in LedgerForge.

All three reports use database-driven calculations. The Trial Balance matched the official verifier with zero mismatches, the P&L matched the official reference figures, and the Balance Sheet satisfied the accounting equation.

All three financial report tests passed, and the complete project test suite finished with **87 passing tests**.

# Phase-4 Task 16 – LedgerForge

## Overview

LedgerForge is an employee management and payroll application built using FastAPI, PostgreSQL, SQLAlchemy and Celery.

Phase 4 focuses on background payroll processing, API versioning, automated testing, Docker containerization and continuous integration using GitHub Actions.

## Technologies Used

- Python 3.12
- FastAPI
- PostgreSQL
- SQLAlchemy
- Celery
- Redis
- Docker and Docker Compose
- Pytest and pytest-cov
- GitHub Actions

## Phase-4 Task 16 Implementation

### 1. Background Payroll Processing

- Implemented background payroll processing using Celery.
- Added batch processing for multiple payroll runs.
- Added a payroll job submission endpoint.
- Added a job progress endpoint to check processing status and results.
- Used Redis as the Celery message broker and result backend.

### 2. API Versioning

Moved application API routes under:

`/api/v1`

The API documentation remains accessible through `/docs` and `/redoc`.

### 3. Automated Testing and Coverage

- Implemented tests for background payroll tasks.
- Updated existing API tests for versioned routes.
- Executed the test suite using Pytest.
- Measured code coverage using pytest-cov.

Latest local test results:

- 91 tests passed.
- 75% code coverage.

### 4. Docker Configuration

Created a Dockerfile to build the LedgerForge application image.

Created a `.dockerignore` file to exclude unnecessary files, including:

- `.env`
- Virtual environments
- Python cache files
- Test files
- Generated output files

Application secrets are supplied through runtime environment configuration rather than copied into the Docker image.

### 5. Docker Compose

Docker Compose manages four services:

- API – FastAPI application
- Database – PostgreSQL
- Queue – Redis
- Worker – Celery background worker

Build and start the services:

```powershell
docker compose up --build -d
```

Check running containers:

```powershell
docker compose ps
```

View application logs:

```powershell
docker compose logs -f api
```

Stop the services:

```powershell
docker compose down
```

### 6. API Access

Once the API container is running:

- Swagger documentation: http://localhost:8000/docs
- ReDoc documentation: http://localhost:8000/redoc
- Health endpoint: http://localhost:8000/api/v1/health

## Getting Started

### Prerequisites

Install:

- Docker Desktop
- Git

### Step 1: Clone the repository

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
cd ledgerforge
```

### Step 2: Configure environment variables

Create your local environment file using the example:

```powershell
Copy-Item .env.example .env
```

Update the environment values as required. Use a secure, unique secret key.

### Step 3: Start Docker services

```powershell
docker compose up --build -d
```

### Step 4: Apply database migrations

For a fresh database, run:

```powershell
docker compose exec api alembic upgrade head
```

The database must also be initialized with the project's required seed data before using seeded application features. Follow the project's documented data-loading procedure.

### Step 5: Verify the application

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
```

Open http://localhost:8000/docs to explore the API.

## Running Tests

Activate the Python virtual environment and install dependencies:

```powershell
pip install -r requirements.txt
```

Run all tests with coverage:

```powershell
python -m pytest --cov=app --cov-report=term-missing
```

## Continuous Integration

GitHub Actions is configured to execute tests automatically on pushes and pull requests.

The workflow:

1. Checks out the repository.
2. Sets up Python.
3. Installs dependencies.
4. Starts PostgreSQL and Redis services.
5. Runs the test suite.
6. Reports code coverage.

Workflow configuration:

`.github/workflows/tests.yml`

## Release

Planned release tag:

`v1.0.0-rc1`

Create the tag after completing the release checks:

```powershell
git tag -a v1.0.0-rc1 -m "LedgerForge Phase 4 Release Candidate 1"
git push origin v1.0.0-rc1
```

## Project Status

Phase 4 Task 16 includes background payroll job infrastructure, API versioning, automated tests, Docker configuration and CI setup.

Final release validation includes:

- Verifying actual 18-month batch processing.
- Strengthening tests for the weakest coverage area.
- Verifying a clean database startup and seed process.
- Running the GitHub Actions workflow successfully.



# TASK 17 – DEPLOYMENT

## 1. Deployment Overview

LedgerForge was deployed to **Render** with a hosted PostgreSQL database. The purpose of this task was to make the application accessible online instead of running it only on a local machine.

**Live API URL:** https://ledgerforge-vj3i.onrender.com

**API Documentation:** https://ledgerforge-vj3i.onrender.com/docs

**Health Check:** https://ledgerforge-vj3i.onrender.com/api/v1/health

## 2. Why I Chose Render

I chose Render for deployment for the following reasons:

- It provides a simple deployment process directly from a GitHub repository.
- It supports Python applications such as FastAPI.
- It provides managed PostgreSQL hosting.
- It allows environment variables to be configured securely without hardcoding database credentials.
- It provides a free plan suitable for testing and demonstrating the application.
- It makes the API accessible through a public URL, including from mobile devices.

I selected Render because it was easy to configure and sufficient for deploying and demonstrating LedgerForge without setting up a separate cloud server.

### Render Free Plan Limitations

- The free web service goes to sleep after 15 minutes of inactivity.
- The first request after inactivity may take longer because of the cold start.
- The free PostgreSQL plan has its own storage and availability limitations.

## 3. Database Configuration

A hosted PostgreSQL database was created on Render and connected to the application using the `DATABASE_URL` environment variable.

The following environment variables were configured in Render:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Hosted PostgreSQL connection |
| `APP_ENV` | Application environment |
| `SECRET_KEY` | JWT authentication security |
| `APP_NAME` | Application name |

Database credentials and secret keys were stored as environment variables instead of being hardcoded in the source code.

## 4. Database Migration and Data Import

After configuring the hosted database, I applied the existing Alembic migrations.

```powershell
alembic upgrade head
```

I then imported the project data into the hosted PostgreSQL database using the existing data-loading scripts.

The following data was imported:

| Data | Records |
|---|---:|
| Departments | 11 |
| Roles | 58 |
| Employees | 745 |
| Employee Assignments | 1,606 |
| Salary Components | 14 |
| Salary Revisions | 2,459 |
| Salary Structures | 12,290 |
| Leave Types | 6 |
| Holidays | 19 |
| Leave Balances | 441 |
| Leave Requests | 3,441 |
| Attendance Records | 150,155 |
| Payroll Parameters | 10 |
| Chart of Accounts | 47 |
| Users | 745 |
| Official Journal Entries | 2,524 |
| Official Journal Lines | 6,784 |
| Vendors | 30 |
| Expenses | 501 |
| Calculated Payroll Items | 7,340 |
| Payroll Runs | 18 |

## 5. Background Jobs

LedgerForge uses Celery and Redis for background payroll processing.

The background job workflow is:

1. The client sends a payroll batch request to the API.
2. The API submits the task to Celery using the configured Redis message broker.
3. A Celery worker picks up the task.
4. The worker processes the payroll calculations.
5. The task result can be checked using the job status endpoint.

### Background Job Endpoints

**Submit a payroll job:**

```http
POST /api/v1/payroll-jobs/
```

Example request:

```json
{
  "run_ids": ["PAYROLL_RUN_ID"]
}
```

**Check job status:**

```http
GET /api/v1/payroll-jobs/{job_id}
```

### Background Job Deployment Limitation

The Celery worker was not deployed on the Render free plan.

Although the API and Redis configuration are available, submitting a background job does not mean that the job will be processed. A running Celery worker is required to consume and execute queued tasks.

Therefore, background payroll job execution was not included in the successful live deployment smoke test.

A separate Celery worker deployment is required to enable complete background job processing in production.

## 6. API Smoke Testing

A `smoke_test.py` script was created to verify the deployed API.

The test checked the following:

| Test | Expected Result | Actual Result |
|---|---|---|
| API Health Check | HTTP 200 | PASS |
| Database Connectivity | Connected | PASS |
| User Login | HTTP 200 | PASS |
| Existing Payroll Record | Found | PASS |
| Payslip Retrieval | HTTP 200 | PASS |

### Smoke Test Results

The live health endpoint returned:

```json
{
  "status": "healthy",
  "database": "connected"
}
```

The login request successfully returned an authentication token.

An existing employee payslip was also retrieved successfully.

Example result:

- Payroll Run: `PR-2025-04`
- Employee ID: `EMP-0002`
- Gross Pay: 179130.40
- Net Pay: 158504.61

**Final Result: All smoke test steps passed.**

## 7. Local Testing and Validation

The application was also tested locally using the existing test suite.

- All 91 local tests passed.
- Journal entries were checked for debit and credit balance.
- Payroll totals were compared against the accounting ledger.
- The live database export was checked using the official validation script. The journal-balance and monthly payroll-to-ledger checks passed; the invoice check encountered a missing `balance_due` column.

## 8. Deployment Outcome

The LedgerForge application was successfully deployed to Render.

The deployment demonstrated:

- Successful FastAPI deployment.
- Hosted PostgreSQL connectivity.
- Successful database migrations.
- Successful import of application data.
- Working JWT authentication.
- Successful retrieval of existing payroll payslips.
- Public API accessibility through a browser and mobile device.

The API and database are operational. Full background payroll processing still requires a separately deployed Celery worker.

**Task 17 deployment and live API smoke testing completed.**



# Task 18 – Performance, Health Monitoring and Database Backups

## 1. Overview

Task 18 focuses on improving the performance, reliability, monitoring, and data safety of the LedgerForge application.

The following features were implemented:

- PostgreSQL query performance analysis and indexing.
- Database-level pagination.
- Redis caching for the Profit and Loss report.
- Database health monitoring.
- Centralized JSON logging.
- PostgreSQL database backup and restore verification.

---

## 2. Redis Caching

### Objective

Reduce repeated database queries and improve response times for frequently requested financial reports.

### Implementation

Redis was integrated into LedgerForge to cache the Profit and Loss report.

The caching implementation is located in:

- `app/routes/financial_reports.py`
- `app/celery_app.py`

The Redis Python package is used to communicate with the Redis server.

### How caching works

1. A user requests the Profit and Loss report.
2. The application generates a unique cache key using the report's start date, end date, and department ID.
3. The application checks Redis for an existing cached report.
4. If the report exists, the cached result is returned without executing the report calculation again.
5. If the report does not exist, the application retrieves the report from PostgreSQL.
6. The result is serialized and stored in Redis.
7. The cached result expires automatically after five minutes.

### Cache key structure

`ledgerforge:reports:profit-loss:{start_date}:{end_date}:{department_id}`

The department ID uses `all` when no department filter is provided.

### Cache expiration

The cache expiration time is configured as:

**300 seconds (5 minutes).**

This ensures that cached reports do not remain available indefinitely.

### Redis failure handling

Redis operations are protected using error handling.

If Redis is unavailable:

- The application logs a warning.
- The application continues to retrieve the report from PostgreSQL.
- The report endpoint remains usable without depending on Redis availability.

This makes Redis an optional performance enhancement rather than a requirement for generating financial reports.

---

## 3. Database Pagination

### Objective

Avoid retrieving large numbers of database records when users only need a limited number of results.

### Implementation

Pagination was implemented using SQLAlchemy's database-level `OFFSET` and `LIMIT`.

The default pagination settings are:

| Parameter | Default | Validation |
|---|---:|---|
| `skip` | 0 | Must be 0 or greater |
| `limit` | 20 | Between 1 and 100 |

### Salary revision history

Pagination was implemented for the salary revision history endpoint.

**Route:** `/api/v1/salary/{employee_id}/history`

The route accepts `skip` and `limit` parameters and passes them to the salary service.

The service applies pagination directly to the SQLAlchemy query using:

- `OFFSET` to skip records.
- `LIMIT` to restrict the number of returned records.
- Ordering by effective date and revision ID.

### Employee listing

The employee listing endpoint already supports pagination using `skip` and `limit`.

### Why database-level pagination?

Instead of retrieving every record and slicing the results in Python, PostgreSQL returns only the requested records.

Benefits include:

- Reduced database result sizes.
- Lower memory usage.
- Faster responses for large datasets.
- Better scalability as the number of employees and salary records increases.

### Testing

The existing test suite was executed after the pagination changes.

**Result: 91 tests passed.**

---

## 4. Database Performance Optimization

### Objective

Identify expensive database queries and improve their execution performance.

### Performance analysis

PostgreSQL's `pg_stat_statements` extension was enabled to collect query execution statistics.

The analysis included:

- Number of query executions.
- Average execution time.
- Maximum execution time.
- Query execution plans using `EXPLAIN ANALYZE`.

### Indexes added

The following indexes were created:

| Table | Index | Column |
|---|---|---|
| `payroll_items` | `idx_payroll_items_run_id` | `run_id` |
| `payroll_runs` | `idx_payroll_runs_period_start` | `period_start DESC` |

### Performance measurements

The grouped payroll item count query was measured before and after adding the index.

| Measurement | Before | After |
|---|---:|---:|
| Grouped payroll item count | 2.136 ms | 1.076 ms |

**Observed improvement: approximately 49.6%.**

The execution plan changed from a sequential scan to an index-only scan for the grouped query.

The index-only scan reported zero heap fetches.

Other query measurements were also collected. However, the initial `pg_stat_statements` measurements and later `EXPLAIN ANALYZE` measurements were not collected using an identical controlled benchmarking method, so they should be treated as indicative rather than directly comparable.

The index on `payroll_runs.period_start` was also created. PostgreSQL continued to prefer a sequential scan for the small payroll runs table, which is reasonable for a table containing only a small number of records.

---

## 5. Database Health Check

### Objective

Verify that the API and PostgreSQL database are available.

### Implementation

The existing health endpoint was improved in `app/main.py`.

**Endpoint:** `/api/v1/health`

The endpoint executes a simple SQL query:

`SELECT 1`

This checks whether the application can successfully communicate with PostgreSQL.

### Successful database connection

When PostgreSQL is available, the endpoint returns HTTP 200.

Example response:

```json
{
  "status": "healthy",
  "database": "connected"
}
```

### Database connection failure

When PostgreSQL is unavailable, the endpoint returns HTTP 503.

Example response:

```json
{
  "detail": {
    "status": "unhealthy",
    "database": "disconnected"
  }
}
```

### Verification

Two scenarios were tested:

1. With PostgreSQL running, the endpoint returned HTTP 200.
2. After temporarily stopping PostgreSQL, the endpoint returned HTTP 503 and reported the database as disconnected.

This verified that the health endpoint checks the actual database connection instead of simply reporting that the API is running.

---

## 6. JSON Logging

### Objective

Provide structured application logs that are easier to search, filter, and analyze.

### Implementation

A centralized logging configuration was added at:

`app/core/logging_config.py`

The configuration includes a custom `JSONFormatter` and a `configure_logging()` function.

The logging configuration is initialized from `app/main.py`.

Uvicorn's following loggers were also configured:

- `uvicorn`
- `uvicorn.error`
- `uvicorn.access`

### JSON log structure

Each log entry contains:

| Field | Description |
|---|---|
| `timestamp` | Time when the event occurred |
| `level` | Log severity, such as INFO or ERROR |
| `logger` | Logger that generated the event |
| `message` | Description of the event |
| `exception` | Exception details when an error occurs |

### Example

```json
{
  "timestamp": "2026-11-18T10:58:47.695+00:00",
  "level": "INFO",
  "logger": "uvicorn.access",
  "message": "172.18.0.1:49282 - \"GET /api/v1/health HTTP/1.1\" 200"
}
```

### Docker log monitoring

Since the API runs inside Docker, application logs are captured by the API container.

They can be viewed using Docker Compose logs.

This allows developers to monitor application startup, HTTP requests, warnings, and errors in JSON format.

---

## 7. Database Backup

### Objective

Create a reliable backup of the LedgerForge PostgreSQL database and verify that it can be restored.

### Backup script

A PowerShell backup script was created at:

`scripts/backup_database.ps1`

Backup files are stored in:

`backups/`

### Backup implementation

The script performs the following operations:

1. Identifies the running PostgreSQL Docker container.
2. Uses PostgreSQL `pg_dump` to create a database backup.
3. Uses the custom format (`-Fc`) to generate a compressed backup.
4. Copies the backup from the Docker container to the local backups directory.
5. Removes the temporary backup file from the container.
6. Displays the generated backup filename and file size.

### Backup file details

| Property | Value |
|---|---|
| Database | `ledgerforge` |
| Backup format | PostgreSQL custom format |
| Backup file | `ledgerforge_20261118_164112.dump` |
| File size | 2,553,878 bytes (approximately 2.55 MB) |
| Storage location | `backups/` |

The backup was created successfully.

---

## 8. Database Restore Verification

### Objective

Verify that the generated backup can restore the database into a separate, fresh PostgreSQL database.

### Restore procedure

A separate database was created:

`ledgerforge_restore_20261118`

The backup was restored into this database using PostgreSQL `pg_restore`.

The original `ledgerforge` database was not overwritten or modified during restoration.

### Restore verification

The restored database was checked for its tables and row counts.

**Results:**

| Verification | Result |
|---|---:|
| Original database tables | 29 |
| Restored database tables | 29 |
| Tables with matching row counts | 29 |
| Tables with mismatched row counts | 0 |

### Important table counts

| Table | Original | Restored |
|---|---:|---:|
| `employees` | 745 | 745 |
| `attendance` | 150,155 | 150,155 |
| `payroll_items` | 7,781 | 7,781 |
| `payroll_runs` | 19 | 19 |
| `salary_revisions` | 2,459 | 2,459 |
| `salary_structures` | 12,290 | 12,290 |
| `journal_entries` | 2,529 | 2,529 |
| `journal_lines` | 6,803 | 6,803 |
| `users` | 745 | 745 |

All 29 tables had matching row counts.

This confirms that the backup was successfully restored and that the restored database contains the same number of records in every table.

---

## 9. Testing Summary

The following verification was completed:

| Feature | Verification result |
|---|---|
| Redis caching implementation | Implemented |
| Pagination | Implemented |
| Existing automated test suite | 91 tests passed |
| PostgreSQL index optimization | EXPLAIN ANALYZE verified |
| Health check with database available | HTTP 200 |
| Health check with database unavailable | HTTP 503 |
| JSON logging | Verified in Docker logs |
| Database backup | Created successfully |
| Database restore | Successful |
| Restored table count | 29 |
| Matching row counts | 29 out of 29 |

---

## 10. Remaining Work

The following items remain before considering Task 18 fully complete:

1. Perform a controlled benchmark of the complete 18-month payroll run and record the execution time.
2. Complete an actual Redis cache-hit verification through repeated report requests.
3. Consider cache invalidation when underlying journal data changes.
4. Optionally perform a Locust load test.

These items should be completed and documented before marking the entire task as fully complete.

---

## 11. Conclusion

Task 18 improved LedgerForge's database performance, report response efficiency, monitoring, and data protection.

Redis caching reduces repeated report calculations, database-level pagination limits unnecessary record retrieval, and PostgreSQL indexes improve query execution.

The health endpoint verifies database availability, while centralized JSON logging makes application events easier to monitor.

Finally, a compressed PostgreSQL backup was successfully created and restored into a separate database. All 29 tables had matching row counts, demonstrating successful backup restoration.

These improvements provide a stronger foundation for running and maintaining LedgerForge in a production environment.

## 9. Payroll Processing and Celery Fallback Mechanism

### Overview

LedgerForge uses Celery for asynchronous payroll processing during local development. However, the application is deployed on Render's free tier, where a continuously running Celery worker is not available.

To handle this limitation, I implemented a **Celery-to-Traditional Processing Fallback Mechanism**.

The mechanism ensures that payroll processing does not remain stuck in a `PENDING` state when a Celery worker is unavailable.

### Why the Fallback Mechanism Is Required

Normally, Celery works with a message broker such as Redis and a separate Celery worker.

The workflow is:

1. The application submits a payroll task to Celery.
2. Redis stores the task in its queue.
3. A Celery worker picks up the task.
4. The worker processes the payroll.
5. The result is returned to the application.

However, Redis is only a message broker. It does not execute tasks by itself.

On Render's free tier, a continuously running background worker is not available. As a result, tasks can remain in the `PENDING` state without being processed.

To overcome this limitation, LedgerForge uses a fallback mechanism that can process payroll directly through the application.

### How the Fallback Mechanism Works

The fallback is controlled through an environment variable:

`RENDER_CELERY_FALLBACK=true`

When enabled on Render:

1. An authorized HR or ADMIN user starts payroll processing.
2. The application attempts to submit the payroll task to Celery.
3. The application waits for up to 6 seconds, checking whether Celery has completed the task.
4. If Celery completes the task within the waiting period, its result is returned.
5. If Celery is unavailable, or the task does not complete within 6 seconds, the application switches to traditional synchronous processing.
6. The payroll is processed directly using the application's payroll processing service.
7. The API returns the actual processing result instead of leaving the request indefinitely pending.

The fallback uses the existing `process_payroll_run()` functionality, avoiding the need for a separate background worker on Render.

### Local Development vs Render Deployment

| Feature | Local Development | Render Deployment |
|---|---|---|
| Processing method | Celery asynchronous processing | Traditional synchronous fallback when needed |
| Redis | Required | Not required for the fallback |
| Celery worker | Required | Not required |
| Environment variable | Fallback disabled | `RENDER_CELERY_FALLBACK=true` |
| Response | Queued task ID | Completed processing result when fallback runs |
| Processing | Background worker | Application process |

This approach allows the same application to support both asynchronous processing locally and reliable payroll execution on the Render free tier.

### Payroll Processing Flowchart

```mermaid
flowchart TD
    A[HR / ADMIN User] --> B[Start Payroll Processing]
    B --> C[POST /api/v1/payroll-jobs/]
    C --> D{RENDER_CELERY_FALLBACK enabled?}

    D -->|No - Local| E[Submit Task to Celery]
    E --> F[Redis Task Queue]
    F --> G[Celery Worker]
    G --> H[Process Payroll]
    H --> I[Return Celery Task Result]

    D -->|Yes - Render| J[Attempt Celery Processing]
    J --> K[Wait and Check for up to 6 Seconds]
    K --> L{Task Completed?}

    L -->|Yes| I
    L -->|No / Worker Unavailable| M[Traditional Processing Fallback]
    M --> N[Call process_payroll_run()]
    N --> O[Process Payroll Directly]
    O --> P[Return Completed Processing Result]

    I --> Q[Payroll Processing Result]
    P --> Q


    Create DRAFT Payroll Run
          |
          v
Start Payroll Processing
          |
          v
       PROCESSED
          |
          v
     HR Approval
          |
          v
       APPROVED
          |
          v
    Payment Execution
          |
          v
         PAID


**Important design point:** The 6-second wait is the time allowed for Celery to complete before switching to traditional processing. It is not a 6-second limit on the actual payroll calculation.

This documents the intended fallback behavior without suggesting that Render is running a permanent Celery worker. <MemoryCite/>