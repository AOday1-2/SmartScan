
import cv2
import numpy as np


def order_points(points):
    """
    Order four points:
    Top-left, Top-right, Bottom-right, Bottom-left.
    """

    points = np.asarray(
        points,
        dtype=np.float32
    ).reshape(4, 2)

    # Sort points by their vertical coordinates.
    y_sorted = points[np.argsort(points[:, 1])]

    top_points = y_sorted[:2]
    bottom_points = y_sorted[2:]

    # Sort top points by horizontal coordinate.
    top_points = top_points[np.argsort(top_points[:, 0])]

    # Sort bottom points by horizontal coordinate.
    bottom_points = bottom_points[np.argsort(bottom_points[:, 0])]

    top_left = top_points[0]
    top_right = top_points[1]

    bottom_left = bottom_points[0]
    bottom_right = bottom_points[1]

    return np.array(
        [
            top_left,
            top_right,
            bottom_right,
            bottom_left
        ],
        dtype=np.float32
    )


def detect_document_contour(
    edges_image,
    min_area_ratio=0.10,
    epsilon_factor=0.02
):
    """
    Detect a suitable four-corner document boundary.

    Steps:
        1. Validate input.
        2. Apply morphological closing.
        3. Find contours.
        4. Sort contours by area.
        5. Approximate contours into polygons.
        6. Validate four-corner geometry.
        7. Return ordered document corners.
    """

    if edges_image is None:
        raise ValueError("Edge image cannot be empty.")

    if len(edges_image.shape) != 2:
        raise ValueError("Input must be a grayscale edge image.")

    if not 0 < min_area_ratio < 1:
        raise ValueError(
            "Minimum area ratio must be between 0 and 1."
        )

    if epsilon_factor <= 0:
        raise ValueError(
            "Approximation factor must be positive."
        )

    height, width = edges_image.shape[:2]

    image_area = height * width

    minimum_area = image_area * min_area_ratio

    # ---------------------------------------
    # STEP 1: MORPHOLOGICAL CLOSING
    # ---------------------------------------

    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (5, 5)
    )

    closed_edges = cv2.morphologyEx(
        edges_image,
        cv2.MORPH_CLOSE,
        kernel,
        iterations=2
    )

    # ---------------------------------------
    # STEP 2: FIND CONTOURS
    # ---------------------------------------

    contours, _ = cv2.findContours(
        closed_edges,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE
    )

    contours = sorted(
        contours,
        key=cv2.contourArea,
        reverse=True
    )

    # ---------------------------------------
    # STEP 3: APPROXIMATION FACTORS
    # ---------------------------------------

    factors = list(dict.fromkeys([
        epsilon_factor,
        0.015,
        0.02,
        0.03,
        0.04
    ]))

    # ---------------------------------------
    # STEP 4: EXAMINE CONTOURS
    # ---------------------------------------

    for contour in contours:

        area = cv2.contourArea(contour)

        if area < minimum_area:
            continue

        perimeter = cv2.arcLength(
            contour,
            True
        )

        for factor in factors:

            approximation = cv2.approxPolyDP(
                contour,
                factor * perimeter,
                True
            )

            # Document must have four corners.
            if len(approximation) != 4:
                continue

            # Quadrilateral must be convex.
            if not cv2.isContourConvex(approximation):
                continue

            corners = order_points(
                approximation.reshape(4, 2)
            )

            # -----------------------------------
            # STEP 5: GEOMETRIC VALIDATION
            # -----------------------------------

            edges = []

            for i in range(4):

                current = corners[i]

                following = corners[(i + 1) % 4]

                length = np.linalg.norm(
                    following - current
                )

                edges.append(length)

            # Reject extremely small sides.
            if min(edges) < 10:
                continue

            # Reject degenerate quadrilaterals.
            if abs(cv2.contourArea(
                corners.astype(np.float32)
            )) < minimum_area:
                continue

            # Return detected document corners.
            return corners

    return None


def draw_document_contour(image_bgr, corners):
    """
    Draw detected document boundary and corner points.
    """

    if image_bgr is None:
        raise ValueError("Input image cannot be empty.")

    output = image_bgr.copy()

    if corners is not None:

        polygon = corners.astype(
            np.int32
        ).reshape(-1, 1, 2)

        cv2.polylines(
            output,
            [polygon],
            True,
            (0, 255, 0),
            5
        )

        for point in corners.astype(np.int32):

            cv2.circle(
                output,
                tuple(point),
                10,
                (0, 0, 255),
                -1
            )

    return output
