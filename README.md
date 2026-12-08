# Legal Invoice Review Automation — Interactive Simulator

Interactive Streamlit browser playground mirroring a 5-tab **Google Sheets + Google Apps Script** legal billing validation engine (`Invoices`, `Approved_Rates`, `Billing_Rules`, `Flagged_Issues`, `Dashboard`).

> **Privacy & Architecture Note:** In production, this workflow runs natively inside Google Sheets via Google Apps Script (`runInvoiceReview`). This public repository and Streamlit app replicate the exact same rule engine using generic, fictional sample data so visitors can test validation rules safely in their browser without accessing private sheets or credentials.

**Live Interactive Simulator:** [Try Legal Invoice Review Automation](https://jomella-legal-invoice-review-demo.streamlit.app/) on Streamlit Community Cloud *(runs in-browser on generic sample data — no login or private Google Sheet credentials required)*

## Configurable Validation Rules (`Billing_Rules`)

| Rule ID | Rule Name | Logic | Severity |
| :--- | :--- | :--- | :--- |
| **R001** | Duplicate line check | Flags identical invoice lines matching firm, matter, timekeeper, work date, description, hours, rate, and amount | High |
| **R002** | Rate exceeds approved rate | Compares billed rate against contracted `Approved_Rates` by law firm, timekeeper, and role | High |
| **R003** | Vague description | Flags non-compliant single-word descriptions (`review`, `work`, `call`, `email`) | Medium |
| **R004** | Excessive daily hours | Sums hours per timekeeper per work date and flags totals exceeding the daily threshold (`8` hrs) | Medium |
| **R005** | Missing matter code | Flags invoice lines with a blank `Matter Code` | High |
| **R006** | Non-approved expense | Flags restricted expense categories (`meals`, `travel`, `printing`) | Medium |

## Project Structure

```text
legal-invoice-review-automation/
├── data/
│   ├── sample_invoices.csv   # Fictional sample invoice line items
│   ├── vendor_rates.csv      # Contracted law firm timekeeper rates
│   └── billing_rules.csv     # Configurable R001–R006 rule thresholds
├── src/
│   ├── __init__.py
│   └── auditor.py            # Python mirror of the Google Apps Script rule engine
├── streamlit_app.py          # Interactive Streamlit Community Cloud playground
├── requirements.txt
└── README.md
