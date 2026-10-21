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
