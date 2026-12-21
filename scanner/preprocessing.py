
import cv2


def to_grayscale(image_bgr):
    """
    Convert a BGR color image into a grayscale image.

    Args:
        image_bgr: Original image in OpenCV BGR format.

    Returns:
        A single-channel grayscale image.
    """
    if image_bgr is None:
        raise ValueError("Input image cannot be empty.")

    gray_image = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

    return gray_image


def apply_gaussian_blur(gray_image, kernel_size=5, sigma=0):
    """
    Apply Gaussian Blur to reduce image noise.

    Args:
        gray_image: Grayscale input image.
        kernel_size: Odd-sized Gaussian kernel (3, 5, 7, etc.).
        sigma: Gaussian standard deviation.
              0 lets OpenCV calculate sigma automatically.

    Returns:
        A smoothed grayscale image.
    """
    if gray_image is None:
        raise ValueError("Input image cannot be empty.")

    if kernel_size <= 0 or kernel_size % 2 == 0:
        raise ValueError("Kernel size must be a positive odd number.")

    blurred_image = cv2.GaussianBlur(
        gray_image,
        (kernel_size, kernel_size),
        sigma
    )

    return blurred_image
