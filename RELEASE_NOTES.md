# LedgerForge — Release Notes v1.0.0

## 1. Project Overview

LedgerForge is a payroll and financial management system built using FastAPI, PostgreSQL, SQLAlchemy, Celery, and Redis.

It supports employee management, payroll processing, statutory deductions, accounting entries, background jobs, and data exports.

## 2. Included Features

- Employee and department management
- Salary structures and salary components
- Payroll processing and approval workflows
- PF, ESI, and tax calculations
- Payroll job processing using Celery and Redis
- Traditional synchronous payroll processing fallback for Render
- Payroll reports and payslips
- Accounting ledger and journal entries
- Authentication and role-based access control
- CSV and Excel exports for employees, payroll, and ledger
- Incremental export endpoints
- API documentation through Swagger UI
- Docker and Docker Compose support
- Database migrations and data loaders

## 3. Not Included

- Frontend web application
- Mobile application
- Automated bank transfers
- Direct integration with external banking systems
- Automated statutory filing with government portals
- Enterprise-grade high-availability infrastructure

## 4. Known Limitations

- Render free-tier services may sleep after inactivity.
- Background worker availability depends on the deployment environment.
- Render uses traditional synchronous payroll processing when the Celery fallback is enabled.
- Incremental exports identify newly created records; they do not capture every modification to existing records because some models do not have an `updated_at` field.
- Exported data depends on the records available in the database.
- Production performance depends on the hosting resources and database capacity.

## 5. Project Startup Guide

### Prerequisites

Install the following:

- Git
- Docker Desktop
- Docker Compose
- Python 3.12 (optional for local development outside Docker)

### Step 1: Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ledgerforge
```

### Step 2: Configure Environment Variables

Create the required `.env` file in the project root.

Configure the database connection, authentication settings, and Redis connection according to the project's environment configuration.

Do not commit `.env` files or expose passwords and secret keys.

### Step 3: Build and Start Docker Containers

```bash
docker compose up --build -d
```

This builds the application image and starts the configured services:

- FastAPI application
- PostgreSQL database
- Redis
- Celery worker

### Step 4: Check Container Status

```bash
docker compose ps
```

Verify that the application, database, Redis, and worker containers are running.

### Step 5: Run Database Migrations

```bash
docker compose exec api alembic upgrade head
```

This applies the database migrations.

### Step 6: Run Data Loaders

Run the project's available data loaders in the appropriate order.

First, inspect the loader scripts:

```bash
Get-ChildItem scripts
```

Execute the relevant loader commands according to their implementation and dependencies.

Load the required master data before importing dependent records.

### Step 7: Verify the Application

Open Swagger UI:

```text
http://localhost:8000/docs
```

Use the documented API endpoints to test authentication, employee management, payroll, accounting, and exports.

### Step 8: View Application Logs

```bash
docker compose logs -f api
```

To view worker logs:

```bash
docker compose logs -f worker
```

To view all service logs:

```bash
docker compose logs -f
```

### Step 9: Stop the Application

```bash
docker compose down
```

To stop containers and remove the local database volume:

```bash
docker compose down -v
```

**Warning:** The second command permanently removes the Docker-managed database volume and its stored data.

## 6. Deployment

LedgerForge is deployed on Render.

Production API:

https://ledgerforge-vj3i.onrender.com

Swagger documentation:

https://ledgerforge-vj3i.onrender.com/docs

The production environment uses environment variables for configuration. Do not use local development credentials or commit production secrets.

## 7. API Export Endpoints

| Endpoint | Purpose |
|---|---|
| GET /api/v1/exports/employees | Export employee records |
| GET /api/v1/exports/employees/changes | Export newly created employee records |
| GET /api/v1/exports/payroll | Export payroll records |
| GET /api/v1/exports/payroll/changes | Export newly created payroll records |
| GET /api/v1/exports/ledger | Export ledger records |
| GET /api/v1/exports/ledger/changes | Export newly created ledger records |

Supported export formats:

- CSV
- XLSX

Date filters are available for standard exports. Incremental exports use the `since` parameter.

## 8. Release Information

**Release:** v1.0.0

**Status:** Initial release

**Deployment:** Render

**Local environment:** Docker Compose

This release represents the completed initial version of LedgerForge, including its core payroll, employee management, accounting, and export functionality.
