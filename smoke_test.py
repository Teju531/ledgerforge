import csv
import json
import base64
import urllib.request
import urllib.error
from pathlib import Path

BASE_URL = "https://ledgerforge-vj3i.onrender.com"
ROOT = Path(__file__).resolve().parent

def request(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(
        BASE_URL + path, data=body, headers=headers, method=method
    )

    with urllib.request.urlopen(req, timeout=90) as response:
        return response.status, response.read()

def main():
    print("1. Checking Render health...")
    status, body = request("GET", "/api/v1/health")
    print("Health:", status, body.decode())

    print("\n2. Reading local test credentials...")
    with open(ROOT / "data/generated_user_credentials.csv", newline="") as f:
        account = next(csv.DictReader(f))

    print("Username:", account["username"])

    print("\n3. Testing login...")
    status, body = request("POST", "/api/v1/auth/login", {
        "username": account["username"],
        "password": account["temporary_password"]
    })
    result = json.loads(body)
    token = result["access_token"]
    print("Login:", status, "- successful")

    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    employee_id = json.loads(base64.urlsafe_b64decode(payload))["sub"]

    print("\n4. Finding an existing payroll record...")
    payroll_file = ROOT / "render_export/payroll_items.csv"
    with open(payroll_file, newline="", encoding="utf-8-sig") as f:
        records = csv.DictReader(f)
        item = next(
            (r for r in records if r["employee_id"] == employee_id),
            None
        )

    if not item:
        print("No imported payroll record found for this account.")
        return

    run_id = item["run_id"]
    print("Found an existing payroll record.")

    print("\n5. Testing live payslip...")
    path = f"/api/v1/payslips/{employee_id}/{run_id}"
    status, body = request("GET", path, token=token)
    payslip = json.loads(body)

    print("Payslip:", status)
    print("Run ID:", payslip["run_id"])
    print("Employee ID:", payslip["employee_id"])
    print("Gross pay:", payslip["gross_pay"])
    print("Net pay:", payslip["net_pay"])

    print("\nSMOKE TEST PASSED")

if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        print("HTTP ERROR:", e.code, e.read().decode())
    except Exception as e:
        print("SMOKE TEST FAILED:", str(e))
