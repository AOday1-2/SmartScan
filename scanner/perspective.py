
import cv2
import numpy as np


def four_point_transform(image, corners):
    """
    Transform a four-corner document into a rectangular image.

    Args:
        image: Original BGR image.
        corners: Four points ordered as:
                 top-left, top-right,
                 bottom-right, bottom-left.

    Returns:
        Perspective-corrected image.
    """

    if image is None:
        raise ValueError("Input image cannot be empty.")

    if corners is None:
        raise ValueError("Document corners were not detected.")

    points = np.asarray(
        corners,
        dtype=np.float32
    ).reshape(4, 2)

    # Unpack ordered corner coordinates.
    top_left = points[0]
    top_right = points[1]
    bottom_right = points[2]
    bottom_left = points[3]

    # Calculate the width of the new document.
    width_top = np.linalg.norm(top_right - top_left)
    width_bottom = np.linalg.norm(bottom_right - bottom_left)

    max_width = int(np.ceil(max(width_top, width_bottom))) + 1

    # Calculate the height of the new document.
    height_right = np.linalg.norm(bottom_right - top_right)
    height_left = np.linalg.norm(bottom_left - top_left)

    max_height = int(np.ceil(max(height_right, height_left))) + 1

    if max_width < 2 or max_height < 2:
        raise ValueError("Detected document dimensions are invalid.")

    # Prevent unexpectedly huge output images.
    if max_width * max_height > 100_000_000:
        raise ValueError("Detected document is too large to transform safely.")

    # Define destination rectangle.
    destination_points = np.array(
        [
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1]
        ],
        dtype=np.float32
    )

    # Calculate perspective transformation matrix.
    matrix = cv2.getPerspectiveTransform(
        points,
        destination_points
    )

    # Apply perspective transformation.
    warped_image = cv2.warpPerspective(
        image,
        matrix,
        (max_width, max_height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    return warped_image
