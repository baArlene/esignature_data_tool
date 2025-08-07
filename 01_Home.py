import streamlit as st

st.set_page_config(
    page_title="E-Signature & Analytics Prototype",
    page_icon="✍️",
    layout="wide"
)

st.title("Digital Governance Platform Prototype")
st.markdown("""
Welcome to the proof-of-concept for a sophisticated, integrated solution.

This platform is designed to showcase three core functionalities, which you can access via the navigation menu on the left:

1.  **Electronic Signature Tool**: A secure and compliant way to sign documents.
2.  **E-Signature Audit Trail Analysis**: An analytics dashboard to analyze signing trends, detect anomalies, and provide valuable insights specifically from the system's audit trail.
3.  **General Data Workspace**: A powerful data tool that allows you to upload your own files and perform custom cleansing, aggregation, and visualization.

""")

st.info("💡 **Tip:** To get started, navigate to the 'E-Signature Tool' page to upload and sign a document, or jump to the 'Data Analysis Tool' to explore the audit trail, as well as other advanced data analytics.")

# st.image("https://i.imgur.com/k4D3oWq.png")
