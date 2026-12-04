#!/usr/bin/env python3
"""
vectorize.py - Deterministic Raster to Clean SVG Vectorizer.
Preprocesses AI raster sketches (PIL) and vectorizes via potrace.
Normalizes SVG output to a standard 512x512 viewBox.
"""

import os
import sys
import argparse
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps, ImageFilter

def preprocess_image(input_path: str, threshold: int = 128, invert: bool = False) -> str:
    """Preprocess image into clean black-and-white 1-bit bitmap for potrace."""
    img = Image.open(input_path).convert("RGBA")
    
    # Create white background for transparent PNGs
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    alpha_composite = Image.alpha_composite(bg, img).convert("L")
    
    # Contrast stretch
    enhanced = ImageOps.autocontrast(alpha_composite, cutoff=2)
    
    # Binarize with threshold
    fn = lambda p: 255 if p > threshold else 0
    binary = enhanced.point(fn, mode="1")
    
    if invert:
        binary = ImageOps.invert(binary.convert("L")).convert("1")

    # Save to temp PBM (Portable Bitmap format required by potrace)
    temp_pbm = tempfile.NamedTemporaryFile(suffix=".pbm", delete=False)
    binary.save(temp_pbm.name)
    return temp_pbm.name

def run_potrace(pbm_path: str, output_svg_path: str, turdsize: int = 4, alphamax: float = 1.0) -> None:
    """Run potrace to generate SVG bezier curves."""
    potrace_bin = "/opt/homebrew/bin/potrace"
    if not os.path.exists(potrace_bin):
        # Fall back to PATH
        potrace_bin = "potrace"
    
    cmd = [
        potrace_bin,
        "-s",  # SVG output
        "--turdsize", str(turdsize),  # Suppress speckles / noise
        "--alphamax", str(alphamax),  # Corner threshold
        "-o", output_svg_path,
        pbm_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"potrace failed: {res.stderr}")

def normalize_svg(svg_path: str, target_size: int = 512) -> None:
    """Normalize SVG: wrap in standard square viewBox and clean styling."""
    with open(svg_path, "r", encoding="utf-8") as f:
        svg_content = f.read()

    # Parse and re-wrap
    try:
        tree = ET.fromstring(svg_content)
        # Extract path elements
        paths = tree.findall(".//{http://www.w3.org/2000/svg}path")
        if not paths:
            paths = tree.findall(".//path")

        # Create standardized clean SVG
        new_svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {target_size} {target_size}" width="{target_size}" height="{target_size}">',
            '  <defs>',
            '    <style>',
            '      .mark-fill { fill: #000000; fill-rule: evenodd; }',
            '    </style>',
            '  </defs>',
            f'  <g id="logo-mark" class="mark-fill">'
        ]
        
        # Check original viewBox to scale properly
        orig_vb = tree.attrib.get("viewBox", "")
        transform = ""
        if orig_vb:
            parts = [float(p) for p in orig_vb.split()]
            if len(parts) == 4:
                _, _, orig_w, orig_h = parts
                s = min(target_size / orig_w, target_size / orig_h) * 0.85
                tx = (target_size - orig_w * s) / 2
                ty = (target_size - orig_h * s) / 2
                # Potrace coordinates are 10x pixel values with Y inverted from bottom-left
                scale_factor = 0.1 * s
                trans_y = ty + s * orig_h
                transform = f' transform="translate({tx:.3f}, {trans_y:.3f}) scale({scale_factor:.6f}, {-scale_factor:.6f})"'

        for p in paths:
            d = p.attrib.get("d", "")
            if d:
                new_svg.append(f'    <path d="{d}"{transform} />')
        
        new_svg.append('  </g>')
        new_svg.append('</svg>\n')

        with open(svg_path, "w", encoding="utf-8") as f:
            f.write("\n".join(new_svg))
    except Exception as e:
        # Fallback: keep potrace output if parsing fails
        pass

def main():
    parser = argparse.ArgumentParser(description="Deterministic Raster to Clean SVG Vectorizer")
    parser.add_argument("input", help="Path to input raster image (PNG, JPG, WebP)")
    parser.add_argument("output", nargs="?", help="Path to output SVG file")
    parser.add_argument("--threshold", type=int, default=140, help="Binarization threshold (0-255)")
    parser.add_argument("--invert", action="store_true", help="Invert black/white polarity")
    parser.add_argument("--size", type=int, default=512, help="Target viewBox size")
    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    if not os.path.exists(input_path):
        print(f"Error: input file {input_path} does not exist", file=sys.stderr)
        sys.exit(1)

    output_path = args.output or os.path.splitext(input_path)[0] + ".svg"
    output_path = os.path.abspath(output_path)

    pbm_path = preprocess_image(input_path, threshold=args.threshold, invert=args.invert)
    try:
        run_potrace(pbm_path, output_path)
        normalize_svg(output_path, target_size=args.size)
        print(f"SUCCESS: Vectorized {input_path} -> {output_path}")
    finally:
        if os.path.exists(pbm_path):
            os.remove(pbm_path)

if __name__ == "__main__":
    main()
