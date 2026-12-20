# scripts/pipeline/compressor.py
import os
import threading

os.environ.setdefault("VIPS_CONCURRENCY", "1")
_AVIF_SEMAPHORE = threading.BoundedSemaphore(max(1, int(os.getenv("CRAWLER_AVIF_WORKERS", "4"))))

import pyvips
try:
    pyvips.cache_set_max(0)
    pyvips.cache_set_max_mem(0)
except Exception:
    pass

import numpy as np


def is_grayscale_page(image: pyvips.Image) -> bool:
    if image.bands < 3:
        return True
    thumb = image.thumbnail_image(64, height=64, size="both").copy_memory().numpy()
    if thumb.ndim < 3 or thumb.shape[2] < 3:
        return True
    diff_rg = np.abs(thumb[:, :, 0].astype(np.int16) - thumb[:, :, 1].astype(np.int16))
    diff_gb = np.abs(thumb[:, :, 1].astype(np.int16) - thumb[:, :, 2].astype(np.int16))
    return bool(np.mean(diff_rg) < 1.5 and np.mean(diff_gb) < 1.5 and np.percentile(diff_rg, 98) < 8)


def save_vips_to_avif(
    img: pyvips.Image,
    output_avif_path: str,
    quality: int = 80,
    effort: int = 2,
) -> dict:
    os.makedirs(os.path.dirname(os.path.abspath(output_avif_path)), exist_ok=True)
    if is_grayscale_page(img):
        img = img.colourspace("b-w")

    w = int(img.width)
    h = int(img.height)
    with _AVIF_SEMAPHORE:
        mem_img = img.copy_memory()
        try:
            mem_img.heifsave(
                output_avif_path,
                Q=quality,
                compression="av1",
                effort=effort,
                subsample_mode="off",
                strip=True,
            )
        finally:
            del mem_img

    return {
        "path": output_avif_path,
        "width": w,
        "height": h,
        "size_bytes": os.path.getsize(output_avif_path),
        "format": "avif",
    }


def compress_to_avif(
    input_path: str,
    output_avif_path: str,
    max_width: int = 1440,
    quality: int = 80,
    effort: int = 2,
) -> dict:
    img = pyvips.Image.new_from_file(input_path, access="random")
    if img.hasalpha():
        img = img.flatten(background=[255, 255, 255])
    if img.width > max_width:
        img = img.resize(max_width / float(img.width), kernel="linear")
    return save_vips_to_avif(img, output_avif_path, quality=quality, effort=effort)
