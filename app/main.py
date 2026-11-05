from fastapi import FastAPI

from app.routes.departments import router as department_router
from app.routes.employees import router as employee_router
from app.routes.salaries import router as salary_router
from app.routes.leaves import router as leave_router
from app.routes.payslips import router as payslip_router
from app.routes.auth import router as auth_router
from app.routes.tax import router as tax_router
from app.routes.statutory_reports import router as statutory_reports_router
from app.routes.financial_reports import router as financial_reports_router

app = FastAPI(
    title="LedgerForge API",
    description="A starter API for the LedgerForge internship task.",
    version="0.0.1",
)

app.include_router(payslip_router)
app.include_router(employee_router)
app.include_router(department_router)
app.include_router(salary_router)
app.include_router(leave_router)
app.include_router(auth_router)
app.include_router(tax_router)
app.include_router(statutory_reports_router)
app.include_router(financial_reports_router)

@app.get("/health")
def health_check():
    return {"status": "healthy"}