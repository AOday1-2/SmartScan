
import cv2


def detect_edges(blurred_image, threshold1=50, threshold2=150):
    """
    Detect image edges using the Canny algorithm.

    Args:
        blurred_image: Grayscale image after Gaussian Blur.
        threshold1: Lower hysteresis threshold.
        threshold2: Upper hysteresis threshold.

    Returns:
        Binary edge image.
    """

    if blurred_image is None:
        raise ValueError("Input image cannot be empty.")

    if len(blurred_image.shape) != 2:
        raise ValueError("Canny input must be a grayscale image.")

    if not (0 <= threshold1 <= 255):
        raise ValueError("Lower threshold must be between 0 and 255.")

    if not (0 <= threshold2 <= 255):
        raise ValueError("Upper threshold must be between 0 and 255.")

    if threshold1 >= threshold2:
        raise ValueError("Threshold1 must be smaller than threshold2.")

    edges = cv2.Canny(
        blurred_image,
        threshold1,
        threshold2
    )

    return edges
