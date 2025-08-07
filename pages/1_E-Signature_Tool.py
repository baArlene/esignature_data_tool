import streamlit as st
import datetime
import io
import hashlib
from streamlit_drawable_canvas import st_canvas
from streamlit_pdf_viewer import pdf_viewer
from PIL import Image
import fitz
from utils import record_audit_event, get_document_hash, verify_document_tamper, load_data

# --- Streamlit UI ---
st.title("Electronic Signature Tool ✍️")
st.markdown("Upload a document, draw your signature, and apply a digital signature.")

# --- User Authentication (Mock) ---
st.header("User Authentication (Prototype) 🔐")
st.info("This section simulates a secure login process with MFA, SSO, and RBAC.")

# Check if the user is already authenticated in the session state
if 'mfa_verified' in st.session_state and st.session_state['mfa_verified']:
    st.success(f"Welcome, {st.session_state['current_user']}! You are authenticated as a **{st.session_state['current_role']}**.")
else:
    # Login UI
    user_id = st.text_input("Enter your User ID (e.g., 'user123', 'admin')", key="user_id_input")
    user_role = st.selectbox("Select your User Role", ["Signatory", "Reviewer", "Admin"], key="user_role_input")
    
    if not user_id:
        st.warning("Please enter a User ID to proceed.")
        st.stop()

    st.session_state['current_user'] = user_id
    st.session_state['current_role'] = user_role
    st.session_state['mfa_verified'] = False
    
    st.subheader("Step 2: Mock Multi-Factor Authentication")
    mfa_code = st.text_input("Enter '1234' for OTP", type="password")
    if st.button("Verify OTP"):
        if mfa_code == "1234":
            st.session_state['mfa_verified'] = True
            st.success(f"Authentication successful for {st.session_state['current_user']} as a **{st.session_state['current_role']}**!")
            st.rerun()
        else:
            st.error("Invalid OTP. Please try again.")
    
    st.stop()

# If we get here, the user is authenticated, so we can display the rest of the app.
if 'signed_doc_bytes' not in st.session_state:
    st.session_state['signed_doc_bytes'] = None
    st.session_state['download_filename'] = None
    st.session_state['mime_type'] = None

st.markdown("---")

# --- Document Verification Section ---
st.header("Verify Signed Document Tamper-Proofing")
st.info("Upload a previously signed document to verify its integrity against the audit trail.")
verify_file = st.file_uploader("Choose a document to verify", type=["pdf", "png", "jpg", "jpeg"], key="verify_uploader")
if verify_file and st.button("Verify Document Integrity"):
    verify_doc_hash = get_document_hash(verify_file)
    verify_doc_name = verify_file.name
    is_verified, message = verify_document_tamper(verify_doc_name, verify_doc_hash)
    if is_verified:
        st.success(f"Verification Successful! {message}")
    else:
        st.error(f"Verification Failed! {message}")

st.markdown("---")

# --- Main E-Signature Flow (RBAC-controlled) ---
if st.session_state['current_role'] in ["Signatory", "Admin"]:
    st.header("1. Upload Document")
    uploaded_file = st.file_uploader("Choose a document (PDF, PNG, JPG)", type=["pdf", "png", "jpg", "jpeg"], key="sign_uploader")

    document_name = "N/A"
    document_content_hash = "N/A"
    
    if 'last_uploaded_file_name' not in st.session_state or st.session_state['last_uploaded_file_name'] != (uploaded_file.name if uploaded_file else None):
        st.session_state['signed_doc_bytes'] = None
        st.session_state['last_uploaded_file_name'] = uploaded_file.name if uploaded_file else None

    if uploaded_file is not None:
        document_name = uploaded_file.name
        document_content_hash = get_document_hash(uploaded_file)
        st.success(f"Document '{document_name}' uploaded successfully.")
        
        if 'last_recorded_doc' not in st.session_state or st.session_state['last_recorded_doc'] != document_name:
            record_audit_event(st.session_state['current_user'], document_name, "Document Uploaded", document_content_hash=document_content_hash)
            st.session_state['last_recorded_doc'] = document_name

        st.subheader("Document Preview:")
        file_extension = document_name.split('.')[-1].lower()

        if file_extension in ["png", "jpg", "jpeg"]:
            st.image(uploaded_file, caption="Uploaded Image Document", use_container_width=True)
        elif file_extension == "pdf":
            pdf_viewer(input=uploaded_file.getvalue(), height=500)
        else:
            st.write(f"Cannot preview .**{file_extension}** files directly.")

        st.markdown("---")

        st.header("2. Workflow & Signature Placement")
        st.info("This demonstrates a document routing through a pre-defined workflow.")
        selected_workflow = st.selectbox(
            "Select a Signing Workflow",
            ("Standard Approval", "Internal Procurement", "Client-Facing Contract")
        )

        st.write("Draw your signature in the box below:")
        canvas_result = st_canvas(
            stroke_width=3, stroke_color="#000000", background_color="#FFFFFF",
            height=150, width=400, key="canvas", display_toolbar=True
        )

        st.subheader("Signature Placement")
        placement_mode = st.radio(
            "Select Placement Mode",
            ("Automatic (Search for 'Signature:')", "Manual (Use Sliders)")
        )

        if placement_mode == "Manual (Use Sliders)":
            pos_x = st.slider("X-coordinate (from left)", 0, 700, 500)
            pos_y = st.slider("Y-coordinate (from top)", 0, 900, 750)
            sig_width = 150
            sig_height = 50
        else:
            pos_x, pos_y, sig_width, sig_height = (None, None, 150, 50)

        st.markdown("---")

        st.header("3. Apply Digital Signature (PKI-based Mock)")
        if st.button("Sign Document Digitally"):
            if canvas_result.image_data is not None:
                st.session_state['signed_doc_bytes'] = None
                signature_image = Image.fromarray(canvas_result.image_data.astype('uint8')).resize((sig_width, sig_height))
                uploaded_file.seek(0)
                original_bytes = uploaded_file.read()
                file_extension = document_name.split('.')[-1].lower()

                try:
                    if file_extension == "pdf":
                        document_stream = io.BytesIO(original_bytes)
                        pdf_document = fitz.open(stream=document_stream, filetype="pdf")
                        first_page = pdf_document.load_page(0)
                        if placement_mode == "Automatic (Search for 'Signature:')":
                            signature_area = first_page.search_for("Signature:")
                            if signature_area:
                                rect = signature_area[0]
                                pos_x, pos_y = rect.x0 + 100, rect.y0 + 20
                                st.success(f"Found 'Signature:' at coordinates ({rect.x0}, {rect.y0}).")
                            else:
                                st.error("Could not find 'Signature:' text. Using manual placement defaults.")
                                pos_x, pos_y = 500, 750
                        
                        signature_buffer = io.BytesIO()
                        signature_image.save(signature_buffer, format="PNG")
                        signature_buffer.seek(0)
                        signature_placement = fitz.Rect(pos_x, pos_y, pos_x + sig_width, pos_y + sig_height)
                        first_page.insert_image(signature_placement, stream=signature_buffer.getvalue())
                        pdf_buffer = io.BytesIO()
                        pdf_document.save(pdf_buffer)
                        pdf_document.close()
                        st.session_state['signed_doc_bytes'] = pdf_buffer.getvalue()
                        st.session_state['download_filename'] = f"signed_{document_name}"
                        st.session_state['mime_type'] = f"application/{file_extension}"

                    elif file_extension in ["png", "jpg", "jpeg"]:
                        if placement_mode == "Automatic (Search for 'Signature:')":
                            st.warning("Automatic placement for images not supported. Using manual placement.")
                        original_image = Image.open(io.BytesIO(original_bytes))
                        original_image.paste(signature_image, (pos_x, pos_y), signature_image)
                        image_buffer = io.BytesIO()
                        original_image.save(image_buffer, format=file_extension)
                        st.session_state['signed_doc_bytes'] = image_buffer.getvalue()
                        st.session_state['download_filename'] = f"signed_{document_name}"
                        st.session_state['mime_type'] = f"image/{file_extension}"
                    else:
                        st.error("Unsupported file type for signature placement.")

                    mock_pki_signature = hashlib.sha256(
                        f"{document_content_hash}-{st.session_state['current_user']}-{datetime.datetime.now()}".encode()
                    ).hexdigest()
                    record_audit_event(
                        st.session_state['current_user'],
                        document_name,
                        "Document Signed Digitally",
                        document_content_hash=document_content_hash,
                        signature_hash=mock_pki_signature
                    )
                    st.success(f"Document '{document_name}' digitally signed by **{st.session_state['current_user']}**!")
                    st.subheader("Mock Certificate Details:")
                    st.json({
                        "Certificate ID": mock_pki_signature[:16] + "...",
                        "Issued To": st.session_state['current_user'],
                        "Issuer": "Mock-CA-Enterprise",
                        "Validity": f"Valid from {datetime.date.today()} to {datetime.date.today() + datetime.timedelta(days=365)}",
                        "Document Hash": document_content_hash
                    })
                    st.success(f"**Email notification sent** to all relevant parties in the '{selected_workflow}' workflow!")
                except Exception as e:
                    st.error(f"An error occurred during signing: {e}")
            else:
                st.error("Please draw your signature before signing the document.")
    else:
        st.info("Please upload a document to begin the signing process.")

    if st.session_state['signed_doc_bytes']:
        st.markdown("---")
        st.header("4. Signed Document Preview")
        file_extension = st.session_state['download_filename'].split('.')[-1]
        if file_extension == "pdf":
            pdf_viewer(input=st.session_state['signed_doc_bytes'], height=500)
        elif file_extension in ["png", "jpg", "jpeg"]:
            st.image(st.session_state['signed_doc_bytes'], use_container_width=True)

        if st.download_button(
            label="Download Signed Document",
            data=st.session_state['signed_doc_bytes'],
            file_name=st.session_state['download_filename'],
            mime=st.session_state['mime_type']
        ):
            st.success("Download complete!")
else:
    st.warning("Based on your role as a **Reviewer**, you do not have permission to sign documents.")

st.markdown("---")
st.sidebar.markdown("### E-Signature Options")
st.sidebar.write("This section will contain more advanced options in a full system.")