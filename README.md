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