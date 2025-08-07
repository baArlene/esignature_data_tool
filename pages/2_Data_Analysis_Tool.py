import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import IsolationForest
import datetime
import numpy as np
from utils import load_data, AUDIT_TRAIL_FILE

# --- Streamlit UI ---
st.title("Data Analysis Tool 📊")
st.markdown("Analyze signing trends, identify potential fraud, and gain insights from the e-signature data.")

# --- Authentication Check (SSO) ---
if 'mfa_verified' not in st.session_state or not st.session_state['mfa_verified']:
    st.warning("You must be logged in to view this page. Please go to the E-Signature tool to log in.")
    st.stop()

st.info(f"Welcome, {st.session_state['current_user']}! You have access to this dashboard.")

# Initialize session state for DataFrames
if 'audit_df' not in st.session_state:
    st.session_state['audit_df'] = load_data()

if 'uploaded_df' not in st.session_state:
    st.session_state['uploaded_df'] = pd.DataFrame()

# --- E-Signature Audit Trail Analysis Section ---
st.header("E-Signature Audit Trail Analysis 📊", divider="blue")
st.markdown("This section is dedicated to analyzing data from the system's `audit_trail.csv` file.")

if st.session_state['audit_df'].empty:
    st.info("The audit trail is empty. Please generate some data using the E-Signature Tool.")
else:
    # Use the audit_df for all analysis in this section
    audit_df = st.session_state['audit_df'].copy()
    
    st.sidebar.header("Filter Audit Data")

    all_dates = audit_df['date'].unique()
    min_date_available = min(all_dates) if len(all_dates) > 0 else datetime.date.today()
    max_date_available = max(all_dates) if len(all_dates) > 0 else datetime.date.today()
    date_range_selection = st.sidebar.date_input("Select Date Range", value=(min_date_available, max_date_available))

    users = ["All"] + list(audit_df['user_id'].unique())
    selected_user = st.sidebar.selectbox("Select User", users)
    
    documents = ["All"] + list(audit_df['document_name'].unique())
    selected_document = st.sidebar.selectbox("Select Document", documents)

    filtered_df = pd.DataFrame()
    
    if len(date_range_selection) == 2:
        start_date = date_range_selection[0]
        end_date = date_range_selection[1]
        
        filtered_df = audit_df[(audit_df['date'] >= start_date) & (audit_df['date'] <= end_date)]

        if selected_user != "All":
            filtered_df = filtered_df[filtered_df['user_id'] == selected_user]

        if selected_document != "All":
            filtered_df = filtered_df[filtered_df['document_name'] == selected_document]
    
        st.subheader("Raw Audit Data")
        st.write(f"Displaying {len(filtered_df)} records.")
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
        st.download_button(
            label="Download Filtered Audit Data",
            data=filtered_df.to_csv(index=False).encode('utf-8'),
            file_name=f'audit_data_{start_date}_to_{end_date}.csv',
            mime='text/csv',
        )
        st.markdown("---")
        
        st.subheader("Summary Metrics")
        col1, col2, col3 = st.columns(3)
        with col1:
            total_docs_signed = filtered_df[filtered_df['action'] == 'Document Signed Digitally'].shape[0]
            st.metric(label="Total Documents Signed", value=total_docs_signed)
        with col2:
            unique_signatories = filtered_df[filtered_df['action'] == 'Document Signed Digitally']['user_id'].nunique()
            st.metric(label="Unique Signatories", value=unique_signatories)
        with col3:
            st.metric(label="Total Actions", value=len(filtered_df))
        st.markdown("---")

        st.subheader("Document Age Analysis")
        uploaded_docs = audit_df[audit_df['action'] == 'Document Uploaded']
        signed_docs = audit_df[audit_df['action'] == 'Document Signed Digitally']['document_name'].unique()
        unsigned_docs_df = uploaded_docs[~uploaded_docs['document_name'].isin(signed_docs)]
        if not unsigned_docs_df.empty:
            unsigned_docs_df = unsigned_docs_df.drop_duplicates(subset=['document_name'], keep='first').copy()
            unsigned_docs_df['time_since_upload'] = (datetime.datetime.now() - pd.to_datetime(unsigned_docs_df['timestamp'])).dt.days.astype(str) + " days"
            st.warning("⚠️ The following documents have not been signed:")
            st.dataframe(unsigned_docs_df[['document_name', 'user_id', 'timestamp', 'time_since_upload']], hide_index=True)
        else:
            st.success("All documents in the selected period have been signed!")
        st.markdown("---")

        st.subheader("Anomaly Detection (Simulated) 🕵️‍♂️")
        if not filtered_df.empty:
            contamination_level = st.slider("Anomaly Sensitivity (Contamination)", 0.01, 0.5, 0.1, 0.01, key="audit_anomaly")
            user_hourly_counts = filtered_df.groupby(['user_id', 'date', 'hour']).size().reset_index(name='signing_count')
            if not user_hourly_counts.empty:
                model = IsolationForest(contamination=contamination_level, random_state=42)
                model.fit(user_hourly_counts[['signing_count']])
                user_hourly_counts['anomaly'] = model.predict(user_hourly_counts[['signing_count']])
                anomalies = user_hourly_counts[user_hourly_counts['anomaly'] == -1]
                if not anomalies.empty:
                    st.warning("### **Potential Anomalies Detected!**")
                    st.dataframe(anomalies, use_container_width=True, hide_index=True)
                else:
                    st.success("No significant anomalies detected.")
            else:
                st.info("Insufficient hourly data to perform anomaly detection.")
        else:
            st.info("Insufficient data to perform anomaly detection.")
    else:
        st.info("Please select both a start and end date in the date range filter.")

st.markdown("---")

# --- General Data Workspace Section ---
st.header("General Data Workspace 📂", divider="orange")
st.markdown("This section allows you to upload and analyze your own data files.")

uploaded_file = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])

if uploaded_file:
    try:
        if uploaded_file.name.endswith('.csv'):
            st.session_state['uploaded_df'] = pd.read_csv(uploaded_file)
        else:
            st.session_state['uploaded_df'] = pd.read_excel(uploaded_file)
        st.success("File uploaded successfully! You can now use the tools below.")
    except Exception as e:
        st.error(f"An error occurred while reading the file: {e}")

if not st.session_state['uploaded_df'].empty:
    df = st.session_state['uploaded_df']
    st.subheader("Uploaded Data Preview")
    st.dataframe(df.head(), use_container_width=True)

    # --- Data Manipulation & Cleaning Features ---
    st.subheader("Data Manipulation & Cleaning 🛠️")
    with st.expander("Show Data Manipulation Tools"):
        st.markdown("#### 1. Data Cleansing")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Drop Rows with Missing Values"):
                rows_before = df.shape[0]
                st.session_state['uploaded_df'].dropna(inplace=True)
                rows_after = df.shape[0]
                st.success(f"Dropped {rows_before - rows_after} rows with missing values.")
        with col2:
            column_to_clean = st.selectbox("Select column for lowercase cleansing", df.columns, key="clean_col_select_uploaded")
            if st.button("Apply Lowercase Cleansing"):
                try:
                    st.session_state['uploaded_df'][column_to_clean] = df[column_to_clean].astype(str).str.lower()
                    st.success(f"Column '{column_to_clean}' converted to lowercase.")
                except Exception as e:
                    st.error(f"Error applying cleansing: {e}")
        
        st.markdown("---")
        st.markdown("#### 2. Column Renaming")
        col3, col4 = st.columns(2)
        with col3:
            column_to_rename = st.selectbox("Select a column to rename", df.columns, key="rename_col_select_uploaded")
        with col4:
            new_column_name = st.text_input("Enter the new column name", key="rename_col_input_uploaded")
        if st.button("Apply Renaming"):
            if column_to_rename and new_column_name:
                st.session_state['uploaded_df'].rename(columns={column_to_rename: new_column_name}, inplace=True)
                st.success(f"Column '{column_to_rename}' renamed to '{new_column_name}'.")
            else:
                st.error("Please select a column and enter a new name.")
    
    st.markdown("---")
    
    # --- Group By and Aggregate Feature ---
    st.subheader("Group By and Aggregate")
    with st.expander("Configure Aggregation"):
        group_by_col = st.selectbox("Select a column to group by:", df.columns, key="groupby_col_uploaded")
        agg_col = st.selectbox("Select a column to aggregate:", df.columns, key="agg_col_uploaded")
        agg_func = st.selectbox("Select an aggregation function:", ["count", "sum", "mean", "median", "max", "min"], key="agg_func_uploaded")
        if st.button("Apply Aggregation"):
            try:
                if agg_func == "count":
                    aggregated_df = df.groupby(group_by_col).size().reset_index(name='count')
                else:
                    aggregated_df = df.groupby(group_by_col)[agg_col].agg(agg_func).reset_index()
                st.success("Aggregation applied successfully!")
                st.dataframe(aggregated_df)
            except Exception as e:
                st.error(f"Error during aggregation: {e}")
    st.markdown("---")

    # --- Dynamic Data Visualization Section ---
    st.subheader("Dynamic Data Visualization 📈")
    with st.expander("Create a Custom Chart"):
        all_columns = df.columns.tolist()
        col_x, col_y = st.columns(2)
        with col_x:
            x_axis = st.selectbox("Select X-axis column", all_columns, key="vis_x_axis_uploaded")
        with col_y:
            y_axis = st.selectbox("Select Y-axis column", all_columns, key="vis_y_axis_uploaded")
        chart_type = st.selectbox("Select Chart Type", ['Bar Chart', 'Line Chart', 'Scatter Plot', 'Histogram', 'Box Plot'], key="vis_chart_type_uploaded")
        if st.button("Generate Chart"):
            fig, ax = plt.subplots(figsize=(10, 6))
            try:
                if chart_type == 'Bar Chart':
                    sns.barplot(x=df[x_axis], y=df[y_axis], ax=ax)
                elif chart_type == 'Line Chart':
                    sns.lineplot(x=df[x_axis], y=df[y_axis], ax=ax)
                elif chart_type == 'Scatter Plot':
                    sns.scatterplot(x=df[x_axis], y=df[y_axis], ax=ax)
                elif chart_type == 'Histogram':
                    sns.histplot(df[x_axis], ax=ax)
                elif chart_type == 'Box Plot':
                    sns.boxplot(x=df[x_axis], y=df[y_axis], ax=ax)
                ax.set_title(f'{chart_type} of {y_axis} vs {x_axis}')
                plt.xticks(rotation=45)
                plt.tight_layout()
                st.pyplot(fig)
            except Exception as e:
                st.error(f"Error generating chart: {e}")
else:
    st.info("Upload a file above to begin using the Data Workspace.")