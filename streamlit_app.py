import pandas as pd
import streamlit as st
from src.auditor import run_invoice_review

st.set_page_config(page_title="Legal Invoice Review Simulator", page_icon="⚖️", layout="wide")

st.title("⚖️ Legal Invoice Review Automation — Interactive Simulator")
st.caption(
    "Interactive browser playground mirroring the Google Sheets + Google Apps Script 5-tab architecture "
    "(Invoices, Approved_Rates, Billing_Rules, Flagged_Issues, Dashboard — generic sample data only)."
)

rates_df = pd.read_csv("data/vendor_rates.csv")
rules_df = pd.read_csv("data/billing_rules.csv", keep_default_na=False)
invoices_df = pd.read_csv("data/sample_invoices.csv", keep_default_na=False)

tab_sim, tab_rules, tab_rates = st.tabs(
    ["1. Invoices, Flagged_Issues & Dashboard", "2. Billing_Rules (Editable)", "3. Approved_Rates (Editable)"]
)

with tab_rules:
    st.subheader("Billing_Rules Tab (Edit Thresholds or Toggle Active = Yes/No)")
    edited_rules = st.data_editor(rules_df, use_container_width=True, hide_index=True)

with tab_rates:
    st.subheader("Approved_Rates Tab (Contracted Law Firm Timekeeper Rates)")
    edited_rates = st.data_editor(rates_df, num_rows="dynamic", use_container_width=True, hide_index=True)

with tab_sim:
    st.subheader("Invoices Tab — Raw Input (Edit Any Cell to Test Validation Rules)")
    edited_invoices = st.data_editor(invoices_df, num_rows="dynamic", use_container_width=True, hide_index=True)

    result_df, issues_df, dashboard_df = run_invoice_review(edited_invoices, edited_rates, edited_rules)

    st.subheader("Dashboard Tab")
    metrics_lookup = dict(zip(dashboard_df["Metric"], dashboard_df["Value"]))
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Invoice Lines Reviewed", metrics_lookup["Invoice Lines Reviewed"])
    c2.metric("Total Issues Flagged", metrics_lookup["Total Issues Flagged"])
    c3.metric("High Severity Issues", metrics_lookup["High Severity Issues"])
    c4.metric("Medium Severity Issues", metrics_lookup["Medium Severity Issues"])
    c5.metric("Clean Invoice Lines", metrics_lookup["Clean Invoice Lines"])

    st.subheader("Invoices Tab — Updated Status & Review Notes")
    st.dataframe(result_df, use_container_width=True, hide_index=True)

    st.subheader("Flagged_Issues Tab")
    if issues_df.empty:
        st.success("Review complete. 0 issue(s) flagged.")
    else:
        st.dataframe(issues_df, use_container_width=True, hide_index=True)