import streamlit as st
import pandas as pd
import datetime
import os
import hashlib

# --- Configuration and Paths ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, '..', 'data')
AUDIT_TRAIL_FILE = os.path.join(DATA_DIR, 'audit_trail.csv')
SIGNED_DOCUMENTS_DIR = os.path.join(DATA_DIR, 'signed_documents')

# Ensure data directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(SIGNED_DOCUMENTS_DIR, exist_ok=True)

# Initialize audit trail CSV with the new column if it doesn't exist
if not os.path.exists(AUDIT_TRAIL_FILE):
    audit_df = pd.DataFrame(columns=['timestamp', 'user_id', 'document_name', 'action', 'document_content_hash', 'signature_hash', 'status'])
    audit_df.to_csv(AUDIT_TRAIL_FILE, index=False)
else:
    # Check if the new column exists and add it if not
    audit_df = pd.read_csv(AUDIT_TRAIL_FILE)
    if 'document_content_hash' not in audit_df.columns:
        audit_df.insert(4, 'document_content_hash', '')
        audit_df.to_csv(AUDIT_TRAIL_FILE, index=False)

# --- Helper Functions ---
def record_audit_event(user_id, document_name, action, document_content_hash="", signature_hash="", status="Success"):
    """Records an event to the audit trail."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_entry = pd.DataFrame([{
        'timestamp': timestamp,
        'user_id': user_id,
        'document_name': document_name,
        'action': action,
        'document_content_hash': document_content_hash,
        'signature_hash': signature_hash,
        'status': status
    }])
    try:
        audit_df = pd.read_csv(AUDIT_TRAIL_FILE)
    except pd.errors.EmptyDataError:
        audit_df = pd.DataFrame(columns=['timestamp', 'user_id', 'document_name', 'action', 'document_content_hash', 'signature_hash', 'status'])
    
    audit_df = pd.concat([audit_df, new_entry], ignore_index=True)
    audit_df.to_csv(AUDIT_TRAIL_FILE, index=False)

def get_document_hash(uploaded_file):
    """Generates a simple hash for the document content."""
    if uploaded_file is not None:
        file_content = uploaded_file.getvalue()
        return hashlib.sha256(file_content).hexdigest()
    return "N/A"

def load_data():
    """Load and preprocess the audit trail data."""
    try:
        df = pd.read_csv(AUDIT_TRAIL_FILE)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['date'] = df['timestamp'].dt.date
        df['hour'] = df['timestamp'].dt.hour
        return df
    except (FileNotFoundError, pd.errors.EmptyDataError):
        st.warning("No audit trail data found. Please use the E-Signature tool first.")
        return pd.DataFrame()

def verify_document_tamper(document_name, current_hash):
    """Verifies a document's hash against the audit trail."""
    try:
        audit_df = pd.read_csv(AUDIT_TRAIL_FILE)
        signed_records = audit_df[(audit_df['document_name'] == document_name) & (audit_df['action'] == 'Document Signed Digitally')]
        
        if not signed_records.empty:
            # We now compare the raw document content hash
            original_hash = signed_records.iloc[-1]['document_content_hash']
            if original_hash == current_hash:
                return True, "Hashes match. Document is verified."
            else:
                return False, f"Hashes mismatch. Document may have been tampered with. Original Hash: {original_hash}"
        else:
            return False, "No signature found in the audit trail for this document."
    except Exception as e:
        return False, f"Error during verification: {e}"