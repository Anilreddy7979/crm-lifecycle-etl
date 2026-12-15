# CRM Lifecycle ETL Pipeline

A Python-based ETL pipeline that processes CRM data, cleans and validates records, calculates lead engagement scores, assigns lifecycle stages, and routes leads to the appropriate business teams.

## Project Overview

This project simulates a nightly CRM data processing pipeline for a subscription-based business.

It extracts data from five CSV files, transforms and validates the records, applies business rules, and loads the processed data into a SQLite warehouse.

The pipeline also generates team-wise CSV queues, rejected-record reports, duplicate activity reports, and duplicate lead mappings.

## Technology Stack

- **Language:** Python
- **Data Processing:** Pandas
- **Database:** SQLite
- **Testing:** Pytest
- **Version Control:** Git and GitHub

## Project Structure

```text
crm-lifecycle-etl/
│
├── data/
│   └── raw/
│       ├── leads.csv
│       ├── activities.csv
│       ├── opportunities.csv
│       ├── orders.csv
│       └── tickets.csv
│
├── docs/
│   ├── decisions.md
│   └── lifecycle_design.md
│
├── output/
│   ├── queues/
│   ├── rejects/
│   └── crm_warehouse.db (generated locally)
│
├── src/
│   ├── __init__.py
│   ├── extract.py
│   ├── transform.py
│   ├── rules.py
│   ├── load.py
│   └── main.py
│
├── sql/
│   └── analytics.sql
│
├── tests/
│   ├── test_rules.py
│   ├── test_load.py
│   ├── test_transform.py
│   └── test_validation.py
│
├── requirements.txt
└── README.md
```

## ETL Pipeline

### 1. Extraction

- Reads five source CSV files.
- Validates the availability of required input files.
- Logs extracted row counts.

### 2. Transformation and Data Quality

- Normalizes email addresses and lead statuses.
- Validates email formats.
- Cleans phone numbers and country values.
- Parses mixed date formats.
- Cleans numeric amounts.
- Deduplicates leads using normalized email addresses.
- Remaps related records to canonical lead IDs.
- Removes exact duplicate activity records and exports them for auditing.
- Quarantines records with invalid foreign keys.

### 3. Lead Scoring and Lifecycle Routing

- Calculates engagement scores using recent activities.
- Assigns lead priorities: High, Medium, and Low.
- Applies business rules to assign each lead exactly one lifecycle stage and team.
- Records a readable routing reason.

### 4. Database Loading

- Loads cleaned records into a SQLite warehouse.
- Tracks processing runs and rule versions.
- Supports idempotent execution for the same run ID.
- Preserves historical records across different rule versions.

### 5. Output Generation

- Exports CSV queues for individual teams.
- Exports rejected records with rejection reasons.
- Exports duplicate activity records.
- Exports duplicate lead ID mappings.

## Lifecycle Teams

The pipeline supports these teams:

- Inside Sales
- Enterprise Sales
- Service
- Renewals
- Customer Success
- Account Management
- Win-back
- Reactivation
- Marketing Nurture

## SQL Analytics

The project includes five SQL analytics queries:

1. Lead count per lifecycle stage.
2. Team workload by priority.
3. Customer lifetime value for accounts in the renewal window.
4. Lead source conversion share for SQL-or-better leads.
5. High-severity unresolved tickets ranked by customer value.

The SQL file includes the five queries, their assumptions, and verified results from the ETL run.

See `sql/analytics.sql`.

## Running the Project

### 1. Clone the repository

```bash
git clone https://github.com/Anilreddy7979/crm-lifecycle-etl.git
cd crm-lifecycle-etl
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the ETL pipeline

```bash
python -m src.main --as-of-date 2026-11-16
```

The processing date is explicitly supplied to ensure reproducible results.

### 5. Run automated tests

```bash
python -m pytest -v
```

## Test Coverage

Automated tests cover:

- Lead scoring and priority assignment.
- Lifecycle routing and routing validation.
- Database idempotency.
- Rule version history.
- Email format validation.
- Handling of invalid and missing email addresses.
- Duplicate activity detection and auditing.
- Supported lead statuses.
- Required-field and foreign-key validation.

**Latest test result:** 14 tests passed.

## Design Documentation

Additional implementation details are available in:

- `docs/lifecycle_design.md` – Lifecycle stages, routing rules, and team assignment.
- `docs/decisions.md` – Business assumptions and technical decisions.

## Author

**Anil Reddy**

Python Full Stack Developer

GitHub: [Anilreddy7979](https://github.com/Anilreddy7979)