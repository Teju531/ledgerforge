from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.dependencies import get_db

from app.routes.departments import router as department_router
from app.routes.employees import router as employee_router
from app.routes.salaries import router as salary_router
from app.routes.leaves import router as leave_router
from app.routes.payslips import router as payslip_router
from app.routes.auth import router as auth_router
from app.routes.tax import router as tax_router
from app.routes.statutory_reports import router as statutory_reports_router
from app.routes.financial_reports import router as financial_reports_router
from app.routes.payroll_jobs import router as payroll_jobs_router
from app.core.logging_config import configure_logging
configure_logging()
from app.routes.exports import router as exports_router

app = FastAPI(
    title="LedgerForge API",
    description="A starter API for the LedgerForge internship task.",
    version="1.0.0",
)

API_PREFIX = "/api/v1"

app.include_router(payslip_router, prefix=API_PREFIX)
app.include_router(employee_router, prefix=API_PREFIX)
app.include_router(department_router, prefix=API_PREFIX)
app.include_router(salary_router, prefix=API_PREFIX)
app.include_router(leave_router, prefix=API_PREFIX)
app.include_router(auth_router, prefix=API_PREFIX)
app.include_router(tax_router, prefix=API_PREFIX)
app.include_router(statutory_reports_router, prefix=API_PREFIX)
app.include_router(financial_reports_router, prefix=API_PREFIX)
app.include_router(payroll_jobs_router, prefix=API_PREFIX)
app.include_router(exports_router, prefix=API_PREFIX)

@app.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected"
        }
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected"
            }
        )
