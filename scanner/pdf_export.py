
import io
import cv2
import numpy as np

from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader


def prepare_image(image):
    """
    Convert an OpenCV image into a PIL image.

    Supports:
        - Grayscale images
        - BGR color images
        - RGB color images are not assumed.
    """

    if image is None:
        raise ValueError("Cannot export an empty image.")

    if not isinstance(image, np.ndarray):
        raise TypeError("Image must be a NumPy array.")

    if image.dtype != np.uint8:
        image = np.clip(image, 0, 255).astype(np.uint8)

    if len(image.shape) == 2:
        return Image.fromarray(image)

    if len(image.shape) == 3 and image.shape[2] == 3:

        rgb_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        return Image.fromarray(rgb_image)

    if len(image.shape) == 3 and image.shape[2] == 4:

        rgba_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGRA2RGBA
        )

        return Image.fromarray(rgba_image)

    raise ValueError("Unsupported image format.")


def generate_pdf(
    images,
    page_size=A4,
    margin=25,
    auto_orientation=False
):
    """
    Generate a multi-page PDF from scanned images.

    Args:
        images: List of OpenCV images.
        page_size: PDF page size (default A4).
        margin: Margin around each scanned page in points.

    Returns:
        PDF document as bytes.
    """

    if not images:
        raise ValueError("No scanned pages available.")

    if margin < 0:
        raise ValueError("Margin cannot be negative.")

    page_width, page_height = page_size

    if margin * 2 >= min(page_width, page_height):
        raise ValueError("Margin is too large for the page size.")

    pdf_buffer = io.BytesIO()

    pdf = canvas.Canvas(
        pdf_buffer,
        pagesize=page_size
    )

    available_width = page_width - (2 * margin)
    available_height = page_height - (2 * margin)

    for index, image in enumerate(images):

        pil_image = prepare_image(image)
        page_width, page_height = page_size
        if auto_orientation and pil_image.width > pil_image.height:
            page_width, page_height = max(page_size), min(page_size)
        pdf.setPageSize((page_width,page_height))
        available_width=page_width-2*margin
        available_height=page_height-2*margin

        image_buffer = io.BytesIO()

        pil_image.save(
            image_buffer,
            format="PNG"
        )

        image_buffer.seek(0)

        image_reader = ImageReader(
            image_buffer
        )

        image_width, image_height = pil_image.size

        # Calculate scale while preserving aspect ratio.
        scale = min(
            available_width / image_width,
            available_height / image_height
        )

        display_width = image_width * scale
        display_height = image_height * scale

        # Center the image on the PDF page.
        x = (page_width - display_width) / 2
        y = (page_height - display_height) / 2

        pdf.drawImage(
            image_reader,
            x,
            y,
            width=display_width,
            height=display_height,
            preserveAspectRatio=True,
            mask="auto"
        )

        # Finish the current PDF page.
        pdf.showPage()

    pdf.save()

    pdf_buffer.seek(0)

    return pdf_buffer.getvalue()
