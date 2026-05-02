import argparse
import sys
from pathlib import Path
try:
    from PIL import Image
except ImportError:
    sys.exit("Error: Pillow is not installed. Run:  pip install Pillow")



SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
DEFAULT_MAX_SIZE      = 1400 
DEFAULT_QUALITY       = 82   



def resize_if_needed(img: Image.Image, max_size: int) -> Image.Image:

    w, h = img.size
    longest = max(w, h)

    if longest <= max_size:
        return img   

    scale = max_size / longest
    new_w = round(w * scale)
    new_h = round(h * scale)

    return img.resize((new_w, new_h), Image.LANCZOS)


def format_bytes(n: int) -> str:
    for unit in ('B', 'KB', 'MB'):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def optimise_image(src: Path, dst_dir: Path, max_size: int, quality: int) -> dict:

    dst = dst_dir / (src.stem + '.webp')

    with Image.open(src) as img:
        if img.mode not in ('RGB', 'RGBA'):
            img = img.convert('RGB')

        img = resize_if_needed(img, max_size)
        img.save(dst, format='WEBP', quality=quality, method=6)

    original_bytes  = src.stat().st_size
    optimised_bytes = dst.stat().st_size
    saved_pct = (1 - optimised_bytes / original_bytes) * 100 if original_bytes else 0

    return {
        'src':             src,
        'dst':             dst,
        'original_bytes':  original_bytes,
        'optimised_bytes': optimised_bytes,
        'saved_pct':       saved_pct,
    }


def run(input_dir: Path, output_dir: Path, max_size: int, quality: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    images = [
        f for f in input_dir.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    if not images:
        print(f"No supported images found in: {input_dir}")
        return

    print(f"\nOptimising {len(images)} image(s)  →  {output_dir}\n")
    print(f"{'File':<40} {'Original':>10} {'Optimised':>10} {'Saved':>8}")
    print("─" * 72)

    total_original  = 0
    total_optimised = 0

    for src in sorted(images):
        try:
            stats = optimise_image(src, output_dir, max_size, quality)
            total_original  += stats['original_bytes']
            total_optimised += stats['optimised_bytes']

            print(
                f"{src.name:<40} "
                f"{format_bytes(stats['original_bytes']):>10} "
                f"{format_bytes(stats['optimised_bytes']):>10} "
                f"{stats['saved_pct']:>7.1f}%"
            )
        except Exception as exc:
            print(f"{src.name:<40} ERROR: {exc}")

    overall_saved = (1 - total_optimised / total_original) * 100 if total_original else 0
    print("─" * 72)
    print(
        f"{'TOTAL':<40} "
        f"{format_bytes(total_original):>10} "
        f"{format_bytes(total_optimised):>10} "
        f"{overall_saved:>7.1f}%"
    )
    print(f"\nDone. Files saved to: {output_dir}\n")



def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Batch-optimise images for web (resizes + converts to WebP).'
    )
    parser.add_argument('--input',    required=True, help='Directory with source images')
    parser.add_argument('--output',   required=True, help='Directory for optimised images')
    parser.add_argument('--max-size', type=int, default=DEFAULT_MAX_SIZE,
                        help=f'Max dimension in px (default: {DEFAULT_MAX_SIZE})')
    parser.add_argument('--quality',  type=int, default=DEFAULT_QUALITY,
                        help=f'WebP quality 0-100 (default: {DEFAULT_QUALITY})')
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_args()
    run(
        input_dir  = Path(args.input),
        output_dir = Path(args.output),
        max_size   = args.max_size,
        quality    = args.quality,
    )
