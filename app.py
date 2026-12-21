
import cv2
import numpy as np
import streamlit as st

from PIL import Image
import io

from scanner.preprocessing import (
    to_grayscale,
    apply_gaussian_blur
)

from scanner.edge_detection import detect_edges

from scanner.contour_detection import (
    detect_document_contour,
    draw_document_contour
)

from scanner.perspective import four_point_transform

from scanner.enhancement import enhance_document

from scanner.pdf_export import generate_pdf


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="SmartScan - Document Scanner",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>

.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #6366F1;
    margin-bottom: 0;
}

.subtitle {
    font-size: 16px;
    color: #888888;
    margin-bottom: 25px;
}

.section-title {
    font-size: 24px;
    font-weight: 700;
}

div[data-testid="stMetric"] {
    background-color: rgba(128,128,128,0.08);
    padding: 12px;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# SESSION STATE
# =========================================================

if "scan_pages" not in st.session_state:
    st.session_state["scan_pages"] = []

if "warped_image" not in st.session_state:
    st.session_state["warped_image"] = None

if "enhanced_image" not in st.session_state:
    st.session_state["enhanced_image"] = None

if "generated_pdf" not in st.session_state:
    st.session_state["generated_pdf"] = None


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def load_image(image_file):
    """
    Load uploaded or captured image.

    Returns:
        image_bgr: OpenCV BGR image.
        image_rgb: RGB image for Streamlit.
    """

    if image_file is None:
        return None, None

    image_bytes = image_file.getvalue()

    pil_image = Image.open(
        io.BytesIO(image_bytes)
    ).convert("RGB")

    image_rgb = np.array(pil_image)

    image_bgr = cv2.cvtColor(
        image_rgb,
        cv2.COLOR_RGB2BGR
    )

    return image_bgr, image_rgb


def image_to_png_bytes(image):
    """
    Convert an OpenCV image to PNG bytes.
    """

    if image is None:
        raise ValueError("Image cannot be empty.")

    success, encoded_image = cv2.imencode(
        ".png",
        image
    )

    if not success:
        raise ValueError("Could not encode image.")

    return encoded_image.tobytes()


# =========================================================
# HEADER
# =========================================================

st.markdown(
    '<p class="main-title">📄 SmartScan</p>',
    unsafe_allow_html=True
)

st.markdown(
    '<p class="subtitle">'
    'Intelligent Document Scanner Using Computer Vision'
    '</p>',
    unsafe_allow_html=True
)


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.title("SmartScan")

page = st.sidebar.radio(
    "Navigation",
    [
        "Document Scanner",
        "My Scans",
        "About SmartScan"
    ]
)


# =========================================================
# PROCESSING SETTINGS
# =========================================================

if page == "Document Scanner":

    st.sidebar.divider()

    st.sidebar.subheader("Preprocessing")

    blur_kernel = st.sidebar.selectbox(
        "Gaussian Blur Kernel",
        [3, 5, 7, 9],
        index=1
    )

    canny_lower = st.sidebar.slider(
        "Canny Lower Threshold",
        0,
        255,
        50
    )

    canny_upper = st.sidebar.slider(
        "Canny Upper Threshold",
        0,
        255,
        150
    )

    st.sidebar.divider()

    st.sidebar.subheader("Document Detection")

    min_area_ratio = st.sidebar.slider(
        "Minimum Contour Area Ratio",
        0.01,
        0.80,
        0.03,
        0.01
    )

    epsilon_factor = st.sidebar.slider(
        "Approximation Factor",
        0.005,
        0.10,
        0.02,
        0.005
    )

    st.sidebar.divider()

    st.sidebar.subheader("Image Enhancement")

    enhancement_method = st.sidebar.selectbox(
        "Enhancement Method",
        [
            "Original Grayscale",
            "CLAHE",
            "Adaptive Threshold",
            "Shadow Removal"
        ],
        index=2
    )

    adaptive_block_size = st.sidebar.selectbox(
        "Adaptive Threshold Block Size",
        [11, 15, 21, 25, 31, 35],
        index=2
    )

    adaptive_constant = st.sidebar.slider(
        "Adaptive Threshold Constant",
        0,
        30,
        10
    )

    clahe_clip_limit = st.sidebar.slider(
        "CLAHE Clip Limit",
        1.0,
        5.0,
        2.0,
        0.5
    )

    shadow_kernel = st.sidebar.selectbox(
        "Shadow Removal Kernel",
        [11, 15, 21, 25, 31],
        index=2
    )


# =========================================================
# PAGE 1: DOCUMENT SCANNER
# =========================================================

if page == "Document Scanner":

    st.title("Document Scanner")

    st.write(
        "Upload a document photograph or capture one using your webcam."
    )

    input_method = st.radio(
        "Choose Image Source",
        ["Upload Image", "Use Webcam"],
        horizontal=True
    )

    image_file = None

    if input_method == "Upload Image":

        image_file = st.file_uploader(
            "Upload your document image",
            type=["jpg", "jpeg", "png"]
        )

    else:

        image_file = st.camera_input(
            "Capture your document"
        )

    # =====================================================
    # IMAGE PROCESSING
    # =====================================================

    if image_file is not None:

        try:

            image_bgr, image_rgb = load_image(
                image_file
            )

            height, width = image_bgr.shape[:2]

            file_size = len(
                image_file.getvalue()
            ) / 1024

            # ---------------------------------------------
            # IMAGE INFORMATION
            # ---------------------------------------------

            st.divider()

            st.subheader("Image Information")

            metric1, metric2, metric3 = st.columns(3)

            metric1.metric(
                "Width",
                f"{width} px"
            )

            metric2.metric(
                "Height",
                f"{height} px"
            )

            metric3.metric(
                "File Size",
                f"{file_size:.2f} KB"
            )

            # ---------------------------------------------
            # PHASE 2: IMAGE PREPROCESSING
            # ---------------------------------------------

            st.divider()

            st.header("Phase 2: Image Preprocessing")

            st.write(
                "Convert the original image to grayscale, "
                "reduce noise and identify important edges."
            )

            gray_image = to_grayscale(
                image_bgr
            )

            blurred_image = apply_gaussian_blur(
                gray_image,
                kernel_size=blur_kernel
            )

            edges_image = detect_edges(
                blurred_image,
                threshold1=canny_lower,
                threshold2=canny_upper
            )

            col1, col2, col3, col4 = st.columns(4)

            with col1:

                st.image(
                    image_rgb,
                    caption="Original Image",
                    use_container_width=True
                )

            with col2:

                st.image(
                    gray_image,
                    caption="Grayscale",
                    clamp=True,
                    use_container_width=True
                )

            with col3:

                st.image(
                    blurred_image,
                    caption="Gaussian Blur",
                    clamp=True,
                    use_container_width=True
                )

            with col4:

                st.image(
                    edges_image,
                    caption="Canny Edge Detection",
                    clamp=True,
                    use_container_width=True
                )

            # ---------------------------------------------
            # PHASE 3: DOCUMENT CONTOUR DETECTION
            # ---------------------------------------------

            st.divider()

            st.header("Phase 3: Document Detection")

            corners = detect_document_contour(
                edges_image,
                min_area_ratio=min_area_ratio,
                epsilon_factor=epsilon_factor
            )

            if corners is None:

                st.warning(
                    "No suitable document boundary was detected."
                )

                st.info(
                    "Try increasing image contrast, improving lighting, "
                    "placing the document on a contrasting surface, "
                    "or adjusting the detection settings."
                )

            else:

                st.success(
                    "Document boundary detected successfully!"
                )

                contour_image = draw_document_contour(
                    image_bgr.copy(),
                    corners
                )

                contour_rgb = cv2.cvtColor(
                    contour_image,
                    cv2.COLOR_BGR2RGB
                )

                detection_col1, detection_col2 = st.columns(2)

                with detection_col1:

                    st.image(
                        contour_rgb,
                        caption="Detected Document Boundary",
                        use_container_width=True
                    )

                with detection_col2:

                    st.subheader("Detected Corners")

                    corner_names = [
                        "Top Left",
                        "Top Right",
                        "Bottom Right",
                        "Bottom Left"
                    ]

                    for name, point in zip(
                        corner_names,
                        corners
                    ):

                        x, y = point

                        st.write(
                            f"**{name}:** ({int(x)}, {int(y)})"
                        )

                # -----------------------------------------
                # PHASE 4: PERSPECTIVE TRANSFORMATION
                # -----------------------------------------

                st.divider()

                st.header(
                    "Phase 4: Perspective Transformation"
                )

                st.write(
                    "Correct the document perspective using "
                    "the four detected corners."
                )

                try:

                    warped_image = four_point_transform(
                        image_bgr,
                        corners
                    )

                    warped_rgb = cv2.cvtColor(
                        warped_image,
                        cv2.COLOR_BGR2RGB
                    )

                    st.session_state["warped_image"] = warped_image

                    perspective_col1, perspective_col2 = st.columns(2)

                    with perspective_col1:

                        st.image(
                            image_rgb,
                            caption="Original Document",
                            use_container_width=True
                        )

                    with perspective_col2:

                        st.image(
                            warped_rgb,
                            caption="Perspective Corrected",
                            use_container_width=True
                        )

                    warped_height, warped_width = warped_image.shape[:2]

                    st.success(
                        f"Transformation completed: "
                        f"{warped_width} × {warped_height} pixels"
                    )

                    st.download_button(
                        label="Download Corrected Image",
                        data=image_to_png_bytes(warped_image),
                        file_name="SmartScan_Corrected.png",
                        mime="image/png",
                        key="download_corrected"
                    )

                    # -------------------------------------
                    # PHASE 5: IMAGE ENHANCEMENT
                    # -------------------------------------

                    st.divider()

                    st.header(
                        "Phase 5: Image Enhancement"
                    )

                    st.write(
                        "Improve document readability using "
                        "different image enhancement algorithms."
                    )

                    enhanced_image = enhance_document(
                        warped_image,
                        method=enhancement_method,
                        block_size=adaptive_block_size,
                        constant=adaptive_constant,
                        clip_limit=clahe_clip_limit,
                        tile_grid_size=8,
                        shadow_kernel=shadow_kernel
                    )

                    st.session_state["enhanced_image"] = enhanced_image

                    enhance_col1, enhance_col2 = st.columns(2)

                    with enhance_col1:

                        st.image(
                            warped_rgb,
                            caption="Original Corrected Document",
                            use_container_width=True
                        )

                    with enhance_col2:

                        st.image(
                            enhanced_image,
                            caption=f"Enhanced: {enhancement_method}",
                            clamp=True,
                            use_container_width=True
                        )

                    st.success(
                        f"Enhancement completed: {enhancement_method}"
                    )

                    st.download_button(
                        label="Download Enhanced Image",
                        data=image_to_png_bytes(enhanced_image),
                        file_name="SmartScan_Enhanced.png",
                        mime="image/png",
                        key="download_enhanced"
                    )

                    # -------------------------------------
                    # ADD TO MULTI-PAGE SCANS
                    # -------------------------------------

                    st.divider()

                    st.header(
                        "Add Document to My Scans"
                    )

                    st.write(
                        "Add the enhanced document as a new page "
                        "in your PDF collection."
                    )

                    if st.button(
                        "➕ Add Page to My Scans",
                        use_container_width=True
                    ):

                        st.session_state["scan_pages"].append(
                            enhanced_image.copy()
                        )

                        # Invalidate any previous PDF.
                        st.session_state["generated_pdf"] = None

                        st.success(
                            "Document added successfully!"
                        )

                        st.rerun()

                except Exception as error:

                    st.error(
                        f"Transformation or enhancement error: {error}"
                    )

        except Exception as error:

            st.error(
                f"Image processing error: {error}"
            )

    else:

        st.info(
            "Upload an image or capture a document to start scanning."
        )


# =========================================================
# PAGE 2: MY SCANS
# =========================================================

elif page == "My Scans":

    st.title("My Scans")

    st.write(
        "Manage your scanned pages and export them into a PDF."
    )

    scan_pages = st.session_state["scan_pages"]

    # ---------------------------------------------
    # EMPTY STATE
    # ---------------------------------------------

    if not scan_pages:

        st.info(
            "No scanned pages yet. Go to Document Scanner "
            "to add your first document."
        )

    else:

        st.success(
            f"You currently have {len(scan_pages)} scanned page(s)."
        )

        # -----------------------------------------
        # DISPLAY SCANNED PAGES
        # -----------------------------------------

        for index, scan in enumerate(scan_pages):

            page_col1, page_col2 = st.columns([3, 1])

            with page_col1:

                st.image(
                    scan,
                    caption=f"Scanned Page {index + 1}",
                    clamp=True,
                    use_container_width=True
                )

            with page_col2:

                st.subheader(
                    f"Page {index + 1}"
                )

                st.write(
                    f"Width: {scan.shape[1]} px"
                )

                st.write(
                    f"Height: {scan.shape[0]} px"
                )

                if st.button(
                    f"Remove Page {index + 1}",
                    key=f"remove_page_{index}"
                ):

                    st.session_state["scan_pages"].pop(index)

                    st.session_state["generated_pdf"] = None

                    st.rerun()

            st.divider()

        # -----------------------------------------
        # PDF EXPORT
        # -----------------------------------------

        st.header("PDF Export")

        st.write(
            "Generate a multi-page PDF containing all your scanned documents."
        )

        if st.button(
            "📄 Generate PDF",
            use_container_width=True
        ):

            try:

                pdf_bytes = generate_pdf(
                    st.session_state["scan_pages"]
                )

                st.session_state["generated_pdf"] = pdf_bytes

                st.success(
                    "Your PDF was generated successfully!"
                )

            except Exception as error:

                st.error(
                    f"PDF generation failed: {error}"
                )

        if st.session_state["generated_pdf"] is not None:

            st.download_button(
                label="📥 Download SmartScan PDF",
                data=st.session_state["generated_pdf"],
                file_name="SmartScan_Document.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        # -----------------------------------------
        # CLEAR ALL PAGES
        # -----------------------------------------

        st.divider()

        if st.button(
            "🗑️ Clear All Scanned Pages",
            use_container_width=True
        ):

            st.session_state["scan_pages"] = []

            st.session_state["generated_pdf"] = None

            st.session_state["warped_image"] = None

            st.session_state["enhanced_image"] = None

            st.rerun()


# =========================================================
# PAGE 3: ABOUT SMARTSCAN
# =========================================================

elif page == "About SmartScan":

    st.title("About SmartScan")

    st.write(
        """
        SmartScan is an intelligent document scanning application
        developed using Python, OpenCV, NumPy and Streamlit.

        The application uses Computer Vision algorithms to detect
        document boundaries, correct perspective distortion,
        improve image quality and export scanned documents as PDF.
        """
    )

    st.divider()

    st.subheader("Technologies Used")

    technologies = [
        "Python",
        "OpenCV",
        "NumPy",
        "Streamlit",
        "Pillow",
        "ReportLab"
    ]

    for technology in technologies:

        st.write(f"• {technology}")

    st.divider()

    st.subheader("Development Phases")

    phases = [
        ("Phase 1", "Image Input and Application Setup"),
        ("Phase 2", "Image Preprocessing and Edge Detection"),
        ("Phase 3", "Document Contour Detection"),
        ("Phase 4", "Perspective Transformation"),
        ("Phase 5", "Image Enhancement"),
        ("Phase 6", "Multi-page Scanning and PDF Export")
    ]

    for phase, description in phases:

        st.markdown(
            f"**{phase}:** {description}"
        )

    st.divider()

    st.subheader("Computer Vision Algorithms")

    algorithms = [
        "Grayscale Conversion",
        "Gaussian Blur",
        "Canny Edge Detection",
        "Morphological Closing",
        "Contour Detection",
        "Polygon Approximation",
        "Perspective Transformation",
        "CLAHE",
        "Adaptive Thresholding",
        "Shadow Reduction"
    ]

    for algorithm in algorithms:

        st.write(f"• {algorithm}")

    st.divider()

    st.caption(
        "SmartScan | Intelligent Document Scanner | Computer Vision Project"
    )
