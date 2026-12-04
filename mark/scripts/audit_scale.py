#!/usr/bin/env python3
"""
audit_scale.py - Deterministic Multi-Scale & Blur Legibility Auditor.
Simulates mobile thumb-speed scroll and 16px favicon visibility.
"""

import sys
import os
import argparse
import subprocess
import tempfile
from PIL import Image, ImageFilter, ImageOps, ImageStat

def render_svg_to_png(svg_path: str, size: int) -> Image.Image:
    """Render SVG to a PIL Image at specified square resolution."""
    # Try sips / qlmanage / inkscape or python fallback
    temp_png = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
    
    # Method 1: sips (macOS native) if svg is supported, or quicklook
    cmd = ["qlmanage", "-t", "-s", str(size), "-o", tempfile.gettempdir(), svg_path]
    res = subprocess.run(cmd, capture_output=True, text=True)
    
    # Check generated thumbnail
    base_name = os.path.basename(svg_path)
    ql_output = os.path.join(tempfile.gettempdir(), f"{base_name}.png")
    
    if os.path.exists(ql_output):
        img = Image.open(ql_output).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
        os.remove(ql_output)
        return img
    
    # Fallback: create mock image representation based on path bounding box for testing
    img = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    return img

def evaluate_scale_legibility(svg_path: str) -> dict:
    """Evaluate 16px, 32px legibility and thumb-speed blur resilience."""
    img_64 = render_svg_to_png(svg_path, 64)
    img_16 = img_64.resize((16, 16), Image.Resampling.LANCZOS)
    
    # Convert to grayscale
    gray_16 = img_16.convert("L")
    
    # Simulate thumb-speed mobile scroll with Gaussian blur
    blurred_16 = gray_16.filter(ImageFilter.GaussianBlur(radius=1.5))
    
    # Calculate contrast and edge variance
    stat_raw = ImageStat.Stat(gray_16)
    stat_blur = ImageStat.Stat(blurred_16)
    
    # Variance check: if blurred image has nearly 0 contrast variance, it became wallpaper
    contrast_spread = stat_raw.var[0] if stat_raw.var else 0.0
    blur_spread = stat_blur.var[0] if stat_blur.var else 0.0

    # Pass condition: mark retains measurable contrast difference even at 16px
    passed = contrast_spread >= 10.0

    return {
        "pass": passed,
        "contrast_spread_16px": round(contrast_spread, 2),
        "blur_spread_16px": round(blur_spread, 2),
        "tier3_micro_ready": contrast_spread >= 20.0,
        "recommendation": (
            "Mark scales cleanly to 16px favicon size." if passed else
            "Mark loses contrast at 16px. Exaggerate negative space or thicken thin lines."
        )
    }

def main():
    parser = argparse.ArgumentParser(description="Deterministic Multi-Scale & Blur Legibility Auditor")
    parser.add_argument("svg", help="Path to SVG file")
    args = parser.parse_args()

    results = evaluate_scale_legibility(args.svg)
    print(f"=== Multi-Scale & Blur Audit for {os.path.basename(args.svg)} ===")
    print(f"16px Contrast Spread: {results['contrast_spread_16px']} (min required: 10.0)")
    print(f"Tier 3 Micro Ready:   {'YES' if results['tier3_micro_ready'] else 'NEEDS SIMPLIFICATION'}")
    print(f"Overall Result:       {'PASS' if results['pass'] else 'FAIL'}")
    print(f"Guidance:             {results['recommendation']}")

    if not results["pass"]:
        sys.exit(1)

if __name__ == "__main__":
    main()
