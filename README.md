# Springer Capital – Referral Program Data Pipeline

## Overview

This project processes referral program datasets, performs data profiling, applies fraud-detection business logic, and generates a final referral validation report.

### Inputs
- 7 CSV source files located in `DE Dataset - intern/`

### Outputs
- `output/referral_report.csv`
- `output/data_profiling.xlsx`

The final report contains 46 validated referral records.

---

## Repository Structure

```text
Greentree Practical Project Folder/
│
├── DE Dataset - intern/
│   ├── lead_log.csv
│   ├── paid_transactions.csv
│   ├── referral_rewards.csv
│   ├── user_logs.csv
│   ├── user_referrals.csv
│   ├── user_referral_logs.csv
│   └── user_referral_statuses.csv
│
├── output/
│   ├── referral_report.csv
│   └── data_profiling.xlsx
│
├── data_dictionary.xlsx
├── Dockerfile
├── pipeline.py
├── README.md
├── requirements.txt
└── Take-Home Test for Data Engineer Intern.pdf
```

---

## Running Locally

### Prerequisites

- Python 3.12+
- pip

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Pipeline

#### Windows PowerShell

```powershell
$env:DATA_DIR="DE Dataset - intern"
$env:OUTPUT_DIR="output"

py -3.12 pipeline.py
```

#### Linux / macOS

```bash
DATA_DIR="DE Dataset - intern" OUTPUT_DIR="output" python pipeline.py
```

---

## Running with Docker

### Build Docker Image

```bash
docker build -t springer-pipeline .
```

### Run Docker Container

#### Windows PowerShell

```powershell
docker run --rm `
  -v "${PWD}\DE Dataset - intern:/data" `
  -v "${PWD}\output:/output" `
  springer-pipeline
```

#### Linux / macOS

```bash
docker run --rm \
  -v "$(pwd)/DE Dataset - intern:/data" \
  -v "$(pwd)/output:/output" \
  springer-pipeline
```

---

## Pipeline Stages

| Stage | Description |
|---|---|
| Load | Reads all CSV files into Pandas DataFrames |
| Profile | Computes null counts, distinct counts, sample values, min/max values |
| Clean | Handles timestamps, null values, string formatting, and type conversions |
| Process | Joins datasets and derives referral source category |
| Fraud Logic | Applies referral validation and fraud-detection rules |
| Output | Generates final CSV report and profiling workbook |

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATA_DIR` | `DE Dataset - intern` | Source CSV directory |
| `OUTPUT_DIR` | `output` | Output directory for generated files |

---

## Business Logic Validation

The pipeline validates referrals using the provided business rules, including:

- reward validation
- transaction verification
- membership status checks
- duplicate prevention
- transaction timing checks
- referral status validation

The final output includes:

```text
is_business_logic_valid
fraud_reason
```

---

## Output Files

### referral_report.csv

Contains:
- referral details
- transaction information
- reward validation
- fraud detection results

### data_profiling.xlsx

Contains:
- null counts
- distinct counts
- sample values
- min/max values
- column-level profiling for all tables

---

## Notes

- All timestamps are stored in UTC and converted to local timezone values.
- The pipeline is implemented entirely using Python and Pandas.
- Running the pipeline multiple times overwrites existing output files.
- No credentials are stored in the project.