import streamlit as st
import os
import sys
import base64
import tempfile
from PIL import Image

st.set_page_config(page_title="VeriFace")
# Import backend modules
from backend.ocr_engine import extr_text_from_img, extract_fields
from backend.face_engine import verify_face
from backend.db_operations import insert_user_record
from backend.liveness_utils import get_webrtc_context


BACKGROUND_IMAGE_PATH = "55.jpg"
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode("utf-8")

if os.path.exists(BACKGROUND_IMAGE_PATH):
    bg_base64 = get_base64_image(BACKGROUND_IMAGE_PATH)
    st.markdown(f"""
    <style>
    .stApp {{
        background-image: url("data:image/jpg;base64,{bg_base64}");
        background-size: cover;
        background-repeat: no-repeat;
        background-attachment: fixed;
        background-position: center center;
        min-height: 100vh;
    }}
    .block-container {{
        margin-left: auto !important;
        margin-right: 2rem !important;
        max-width: 700px;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        text-align: left;
    }}
    </style>
    """, unsafe_allow_html=True)
else:
    st.warning(f"Background image not found at {BACKGROUND_IMAGE_PATH}")

# instructions for the users
st.sidebar.markdown("<h2>📘 How to Use</h2>", unsafe_allow_html=True)
st.sidebar.info("""
1. Select your ID type (PAN or Aadhaar).
2. Upload an ID card image (JPG/PNG).
3. Upload a selfie image (JPG/PNG).
4. Start camera and blink for liveness check.
5. Click on blink test 
6. Run verification."""
)
# App header
st.markdown(
    """
    <div style="text-align:center;">
        <h1>🔐 Automatic face Verification Portal</h1>
        <p>Secure identity check using ID + Liveness + Face Match</p>
    </div>
    """, unsafe_allow_html=True
)

# ID Type selector
id_type = st.selectbox("Select ID Type", options=["PAN", "Aadhaar"])

# Upload columns for ID and selfie images
col1, col2 = st.columns(2)
with col1:
    st.markdown('<div class="upload-label id-label">🆔 Upload ID Card (JPG/PNG)</div>', unsafe_allow_html=True)
    id_image_file = st.file_uploader("", type=["jpg", "jpeg", "png"], key="id")
with col2:
    st.markdown('<div class="upload-label selfie-label">🤳 Upload Selfie (JPG/PNG)</div>', unsafe_allow_html=True)
    selfie_image_file = st.file_uploader("", type=["jpg", "jpeg", "png"], key="selfie")

# Initialize session state variables
if "liveness_passed" not in st.session_state:
    st.session_state["liveness_passed"] = False
if "blink_ctx" not in st.session_state:
    st.session_state["blink_ctx"] = None
if "camera_active" not in st.session_state:
    st.session_state["camera_active"] = False

# Liveness Detection section
st.markdown("### 👁 Liveness Detection")
if st.button("▶ Start Camera", key="start_camera_btn"):
    st.session_state["camera_active"] = True
ctx = None
if st.session_state.get("camera_active", False):
    st.session_state["blink_ctx"] = get_webrtc_context()
    ctx = st.session_state["blink_ctx"]
if ctx and ctx.state.playing:
    st.info("📹 Camera running... Please blink clearly.")
    if st.button("👁 Check Blink"):
        processor = ctx.video_processor
        if processor and getattr(processor, "blinked", False):
            st.session_state["liveness_passed"] = True
            st.success("✅ Liveness check passed! You blinked.")
            st.session_state["camera_active"] = False
            st.session_state["blink_ctx"] = None
        else:
            st.error("❌ Blink not detected. Please try again.")
else:
    if not st.session_state.get("camera_active", False):
        st.info("▶ Click 'Start Camera' to begin liveness detection.")

# Run Verification button and process
if st.button("▶ Run Verification"):
    if not (id_image_file and selfie_image_file):
        st.warning("⚠ Please upload both the ID card and selfie images.")
    elif not st.session_state["liveness_passed"]:
        st.error("❌ Please complete the liveness check before verification.")
    else:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as id_tmp, \
             tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as selfie_tmp:
            id_tmp.write(id_image_file.read())
            selfie_tmp.write(selfie_image_file.read())
            id_img_path = id_tmp.name
            selfie_img_path = selfie_tmp.name
        # OCR & parse
        st.markdown("### 📝 Extracted Text")
        raw_text = extract_text_from_image(id_img_path)
        st.code(raw_text)
        st.markdown("### 🔍 Parsed Fields")
        parsed = extract_fields(raw_text)
        if parsed:
            for key, val in parsed.items():
                st.write(f"{key.capitalize()}: {val}")
        else:
            st.warning("⚠ Could not extract useful fields from the ID.")
        # Face verification
        st.markdown("### 🧑‍🤝‍🧑 Face Match")
        match, msg = verify_face(id_img_path, selfie_img_path)
        if match:
            st.success("✅ Face Match Successful!")
            insert_user_record(
                name=parsed.get('name',''), email=parsed.get('email',''), contact=parsed.get('contact',''),
                address=parsed.get('address',''), image_path="Not Saved Yet",
                id_number=parsed.get('id',''), father_name=parsed.get('father_name',''), dob=parsed.get('dob','')
            )
            st.info("📥 User data saved to database.")
            st.session_state["camera_active"] = False
            st.session_state["blink_ctx"] = None
        else:
            st.error(f"❌ Face Match Failed. Reason: {msg}")
        os.remove(id_img_path)
        os.remove(selfie_img_path)
# Footer spacing
st.markdown("<br><br>", unsafe_allow_html=True)
