#!/usr/bin/env python3
"""
contact_sheet.py - Deterministic 2x2 Concept Contact Sheet Generator.
Assembles 4 lo-res concept sketches into a single numbered composite image
with clear quadrant badges for rapid visual triage.
"""

import os
import sys
import argparse
from PIL import Image, ImageDraw, ImageFont

def create_contact_sheet(image_paths: list[str], output_path: str, size_per_quadrant: int = 512) -> str:
    """Compose 4 images into a 2x2 numbered contact sheet."""
    if len(image_paths) < 4:
        raise ValueError(f"Expected at least 4 image paths, got {len(image_paths)}")

    # Canvas dimensions: 2x2 with 8px gutter and 16px outer margin
    gutter = 8
    margin = 16
    total_w = size_per_quadrant * 2 + gutter + margin * 2
    total_h = size_per_quadrant * 2 + gutter + margin * 2

    sheet = Image.new("RGB", (total_w, total_h), (244, 246, 248)) # Mineral light background
    draw = ImageDraw.Draw(sheet)

    positions = [
        (margin, margin),
        (margin + size_per_quadrant + gutter, margin),
        (margin, margin + size_per_quadrant + gutter),
        (margin + size_per_quadrant + gutter, margin + size_per_quadrant + gutter)
    ]

    for idx, (img_path, pos) in enumerate(zip(image_paths[:4], positions)):
        if not os.path.exists(img_path):
            raise FileNotFoundError(f"Image file not found: {img_path}")

        im = Image.open(img_path).convert("RGBA")
        im_resized = im.resize((size_per_quadrant, size_per_quadrant), Image.Resampling.LANCZOS)
        
        # Paste quadrant image
        sheet.paste(im_resized, pos, im_resized if im.mode == "RGBA" else None)

        # Draw quadrant outline
        draw.rectangle(
            [pos[0], pos[1], pos[0] + size_per_quadrant, pos[1] + size_per_quadrant],
            outline=(220, 224, 230),
            width=2
        )

        # Draw numbered badge pill [1], [2], etc.
        badge_num = f"[{idx + 1}]"
        badge_w, badge_h = 44, 32
        bx = pos[0] + 16
        by = pos[1] + 16

        draw.rounded_rectangle([bx, by, bx + badge_w, by + badge_h], radius=6, fill=(16, 27, 36)) # Dark navy pill
        draw.text((bx + 11, by + 7), badge_num, fill=(255, 255, 255))

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    sheet.save(output_path, "JPEG", quality=92)
    return output_path

def main():
    parser = argparse.ArgumentParser(description="Deterministic 2x2 Contact Sheet Generator")
    parser.add_argument("images", nargs="+", help="Paths to 4 concept images")
    parser.add_argument("--out", "-o", default="./contact-sheet-2x2.jpg", help="Output contact sheet path")
    parser.add_argument("--size", type=int, default=512, help="Resolution per quadrant (default: 512)")
    args = parser.parse_args()

    if len(args.images) < 4:
        print("Error: Need at least 4 image files for a 2x2 contact sheet.", file=sys.stderr)
        sys.exit(1)

    out = create_contact_sheet(args.images, args.out, size_per_quadrant=args.size)
    print(f"SUCCESS: Assembled 2x2 contact sheet -> {out}")

if __name__ == "__main__":
    main()
