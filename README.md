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