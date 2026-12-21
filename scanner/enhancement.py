
import cv2
import numpy as np


def _to_grayscale(image):
    """
    Convert a BGR or grayscale image into grayscale.
    """
    if image is None:
        raise ValueError("Input image cannot be empty.")

    if len(image.shape) == 2:
        return image.copy()

    if len(image.shape) == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    raise ValueError("Input must be a grayscale or BGR image.")


def apply_clahe(
    image,
    clip_limit=2.0,
    tile_grid_size=8
):
    """
    Improve local image contrast using CLAHE.

    Args:
        image: BGR or grayscale input image.
        clip_limit: Limits contrast amplification.
        tile_grid_size: Number of tiles in each direction.

    Returns:
        Contrast-enhanced grayscale image.
    """

    gray = _to_grayscale(image)

    if clip_limit <= 0:
        raise ValueError("Clip limit must be greater than zero.")

    if tile_grid_size < 1:
        raise ValueError("Tile grid size must be positive.")

    clahe = cv2.createCLAHE(
        clipLimit=clip_limit,
        tileGridSize=(tile_grid_size, tile_grid_size)
    )

    enhanced = clahe.apply(gray)

    return enhanced


def apply_adaptive_threshold(
    image,
    block_size=21,
    constant=10
):
    """
    Convert a document into a black-and-white image
    using Gaussian adaptive thresholding.

    Args:
        image: BGR or grayscale input image.
        block_size: Odd-sized neighborhood used for thresholding.
        constant: Value subtracted from the local threshold.

    Returns:
        Binary black-and-white image.
    """

    gray = _to_grayscale(image)

    if block_size < 3 or block_size % 2 == 0:
        raise ValueError(
            "Block size must be an odd number greater than or equal to 3."
        )

    binary = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        block_size,
        constant
    )

    return binary


def remove_shadows(
    image,
    kernel_size=21
):
    """
    Reduce shadows and uneven illumination.

    The algorithm estimates the background illumination,
    then divides the original grayscale image by that estimate.

    Args:
        image: BGR or grayscale input image.
        kernel_size: Size of the background estimation kernel.

    Returns:
        Shadow-reduced grayscale image.
    """

    gray = _to_grayscale(image)

    if kernel_size < 3 or kernel_size % 2 == 0:
        raise ValueError(
            "Kernel size must be an odd number greater than or equal to 3."
        )

    # Estimate the local background illumination.
    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (kernel_size, kernel_size)
    )

    dilated = cv2.dilate(
        gray,
        kernel
    )

    background = cv2.medianBlur(
        dilated,
        kernel_size
    )

    # Remove uneven illumination.
    corrected = cv2.divide(
        gray,
        background,
        scale=255
    )

    # Normalize intensity values.
    corrected = cv2.normalize(
        corrected,
        None,
        0,
        255,
        cv2.NORM_MINMAX
    )

    return corrected


def enhance_document(
    image,
    method="Adaptive Threshold",
    block_size=21,
    constant=10,
    clip_limit=2.0,
    tile_grid_size=8,
    shadow_kernel=21
):
    """
    Apply the selected document enhancement method.

    Available methods:
        - Original Grayscale
        - CLAHE
        - Adaptive Threshold
        - Shadow Removal

    Returns:
        Enhanced grayscale image.
    """

    if method == "Original Grayscale":

        return _to_grayscale(image)

    elif method == "CLAHE":

        return apply_clahe(
            image,
            clip_limit=clip_limit,
            tile_grid_size=tile_grid_size
        )

    elif method == "Adaptive Threshold":

        return apply_adaptive_threshold(
            image,
            block_size=block_size,
            constant=constant
        )

    elif method == "Shadow Removal":

        return remove_shadows(
            image,
            kernel_size=shadow_kernel
        )

    else:

        raise ValueError(
            f"Unsupported enhancement method: {method}"
        )
