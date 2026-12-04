#!/usr/bin/env python3
"""
export_matrix.py - Deterministic 3-Tier Responsive Asset Exporter with Optical Compensation.
Packages full lockup, icon mark, and micro favicon assets with:
- 8x8 harmonic modular gridding
- Optical irradiation erosion for dark-surface variants (Will Paterson principle)
- Robust XML DOM handling (prevents duplicate attributes, preserves fill-rule, escapes text)
"""

import os
import sys
import copy
import argparse
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape

# Register standard SVG namespace to prevent ns0 prefixes in serialized output
ET.register_namespace("", "http://www.w3.org/2000/svg")
SVG_NS = "{http://www.w3.org/2000/svg}"

def parse_svg(svg_path: str) -> ET.Element:
    """Parse SVG into XML ElementTree root."""
    tree = ET.parse(svg_path)
    return tree.getroot()

def generate_full_lockup(svg_mark_path: str, brand_name: str, output_path: str) -> None:
    """
    Combine primary mark with horizontal typographic wordmark locked to an 8x8 harmonic grid.
    Grid standard:
    - ViewBox: 1024 x 256 (128 x 32 modular units of 8px)
    - Mark bounds: 192 x 192 (24 x 24 units), centered at Y=32 (4 units)
    - Icon Margin Left: X=32 (4 units)
    - Gap: 48px (6 units)
    - Wordmark Start: X=272 (34 units)
    - Wordmark Baseline: Y=152 (19 units)
    """
    root = parse_svg(svg_mark_path)
    
    # Extract mark elements (find group with id="logo-mark" or first group, or all paths)
    mark_g = root.find(f".//{SVG_NS}g[@id='logo-mark']")
    if mark_g is None:
        mark_g = root.find(f".//{SVG_NS}g")
    if mark_g is None:
        mark_g = ET.Element(f"{SVG_NS}g", id="logo-mark")
        for child in list(root):
            if child.tag != f"{SVG_NS}defs":
                mark_g.append(copy.deepcopy(child))
    else:
        mark_g = copy.deepcopy(mark_g)

    # Ensure fill-rule is preserved
    mark_g.attrib["fill-rule"] = "evenodd"

    # 192 / 512 = 0.375 exact scale factor
    scale = 0.375
    tx = 32.0
    ty = 32.0

    # Build root SVG for lockup
    lockup = ET.Element(f"{SVG_NS}svg", {
        "viewBox": "0 0 1024 256",
        "width": "1024",
        "height": "256"
    })

    defs = ET.SubElement(lockup, f"{SVG_NS}defs")
    style = ET.SubElement(defs, f"{SVG_NS}style")
    style.text = (
        ".brand-mark { fill: #000000; fill-rule: evenodd; }\n"
        "      .brand-text { font-family: -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, sans-serif; "
        "font-weight: 800; font-size: 56px; fill: #000000; letter-spacing: -0.5px; }"
    )

    # Wrapper group for 8x8 harmonic positioning
    grid_wrapper = ET.SubElement(lockup, f"{SVG_NS}g", {
        "transform": f"translate({tx:.1f}, {ty:.1f}) scale({scale:.4f})",
        "class": "brand-mark"
    })
    grid_wrapper.append(mark_g)

    # Text element with proper XML escaping
    text_elem = ET.SubElement(lockup, f"{SVG_NS}text", {
        "x": "272",
        "y": "152",
        "class": "brand-text"
    })
    text_elem.text = brand_name.upper()

    tree = ET.ElementTree(lockup)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=False)

def generate_eroded_dark_variant(
    svg_mark_path: str,
    output_path: str,
    bg_color: str = "#101B24",
    mark_color: str = "#88CBD0",
    erosion_factor: float = 0.975
) -> None:
    """
    Generate dark-surface variant with optical erosion (irradiation compensation).
    White/light marks expand visually on dark surfaces; applying a ~2.5% contraction
    ensures perceived stroke weight matches the light-surface baseline.
    """
    if not (0.5 <= erosion_factor <= 1.0):
        raise ValueError(f"Erosion factor must be between 0.5 and 1.0, got {erosion_factor}")

    root = parse_svg(svg_mark_path)
    
    # Get viewBox dimensions to find center pivot
    vb = root.attrib.get("viewBox", "0 0 512 512").split()
    if len(vb) == 4:
        vb_w, vb_h = float(vb[2]), float(vb[3])
    else:
        vb_w, vb_h = 512.0, 512.0
    
    cx, cy = vb_w / 2.0, vb_h / 2.0
    erosion_tx = cx * (1.0 - erosion_factor)
    erosion_ty = cy * (1.0 - erosion_factor)

    # Extract source mark elements
    mark_g = root.find(f".//{SVG_NS}g[@id='logo-mark']")
    if mark_g is None:
        mark_g = root.find(f".//{SVG_NS}g")
    if mark_g is None:
        mark_g = ET.Element(f"{SVG_NS}g", id="logo-mark")
        for child in list(root):
            if child.tag != f"{SVG_NS}defs":
                mark_g.append(copy.deepcopy(child))
    else:
        mark_g = copy.deepcopy(mark_g)

    # Clean explicit dark child fills to allow inheritance of mark_color
    for path in mark_g.iter(f"{SVG_NS}path"):
        curr_fill = path.attrib.get("fill", "")
        if curr_fill.lower() in {"#000", "#000000", "black", ""}:
            path.attrib["fill"] = mark_color

    dark_svg = ET.Element(f"{SVG_NS}svg", {
        "viewBox": f"0 0 {int(vb_w)} {int(vb_h)}",
        "width": f"{int(vb_w)}",
        "height": f"{int(vb_h)}"
    })

    # Background rect
    ET.SubElement(dark_svg, f"{SVG_NS}rect", {
        "width": f"{int(vb_w)}",
        "height": f"{int(vb_h)}",
        "rx": "40",
        "fill": bg_color
    })

    # Erosion transform wrapper
    erosion_wrapper = ET.SubElement(dark_svg, f"{SVG_NS}g", {
        "transform": f"translate({erosion_tx:.3f}, {erosion_ty:.3f}) scale({erosion_factor:.4f})"
    })
    mark_g.attrib["fill"] = mark_color
    mark_g.attrib["fill-rule"] = "evenodd"
    erosion_wrapper.append(mark_g)

    tree = ET.ElementTree(dark_svg)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=False)

def generate_micro_mark(svg_mark_path: str, output_path: str) -> None:
    """Generate high-contrast micro favicon variant without duplicate attributes."""
    root = parse_svg(svg_mark_path)
    root.attrib["width"] = "32"
    root.attrib["height"] = "32"
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(output_path, encoding="utf-8", xml_declaration=False)

def export_asset_matrix(
    svg_path: str,
    brand_name: str,
    output_dir: str,
    dark_bg: str = "#101B24",
    dark_mark: str = "#88CBD0",
    erode: float = 0.975
) -> list[str]:
    """Generate all responsive delivery deliverables with optical corrections."""
    os.makedirs(output_dir, exist_ok=True)
    generated = []

    import re
    brand_slug = re.sub(r"[^a-z0-9_-]+", "-", brand_name.lower().strip().replace(" ", "-")).strip("-")

    # 1. Tier 1: Full Lockup (8x8 Harmonic Modular Grid)
    t1_path = os.path.join(output_dir, f"{brand_slug}-lockup-horizontal.svg")
    generate_full_lockup(svg_path, brand_name, t1_path)
    generated.append(t1_path)

    # 2. Tier 2: Primary Icon Mark (512x512)
    t2_path = os.path.join(output_dir, f"{brand_slug}-icon-512x512.svg")
    root_icon = parse_svg(svg_path)
    root_icon.attrib["width"] = "512"
    root_icon.attrib["height"] = "512"
    ET.ElementTree(root_icon).write(t2_path, encoding="utf-8", xml_declaration=False)
    generated.append(t2_path)

    # 3. Tier 3: Micro Favicon Mark (32x32 clean)
    t3_path = os.path.join(output_dir, f"{brand_slug}-favicon-32x32.svg")
    generate_micro_mark(svg_path, t3_path)
    generated.append(t3_path)

    # 4. Circular Avatar Mask Preview
    avatar_path = os.path.join(output_dir, f"{brand_slug}-avatar-circle.svg")
    root_av = parse_svg(svg_path)
    
    avatar_svg = ET.Element(f"{SVG_NS}svg", {
        "viewBox": "0 0 512 512",
        "width": "512",
        "height": "512"
    })
    defs = ET.SubElement(avatar_svg, f"{SVG_NS}defs")
    clip = ET.SubElement(defs, f"{SVG_NS}clipPath", id="circle-mask")
    ET.SubElement(clip, f"{SVG_NS}circle", cx="256", cy="256", r="240")
    
    masked_g = ET.SubElement(avatar_svg, f"{SVG_NS}g", {"clip-path": "url(#circle-mask)"})
    ET.SubElement(masked_g, f"{SVG_NS}rect", width="512", height="512", fill="#F4F6F8")
    
    mark_g = root_av.find(f".//{SVG_NS}g[@id='logo-mark']")
    if mark_g is not None:
        mark_copy = copy.deepcopy(mark_g)
        mark_copy.attrib["fill-rule"] = "evenodd"
        masked_g.append(mark_copy)
    
    tree_av = ET.ElementTree(avatar_svg)
    ET.indent(tree_av, space="  ")
    tree_av.write(avatar_path, encoding="utf-8", xml_declaration=False)
    generated.append(avatar_path)

    # 5. Dark Mode Card Variant (with Optical Irradiation Erosion)
    dark_path = os.path.join(output_dir, f"{brand_slug}-dark.svg")
    generate_eroded_dark_variant(svg_path, dark_path, bg_color=dark_bg, mark_color=dark_mark, erosion_factor=erode)
    generated.append(dark_path)

    return generated

def main():
    parser = argparse.ArgumentParser(description="Deterministic 3-Tier Responsive Asset Exporter with Optical Compensation")
    parser.add_argument("svg", help="Path to normalized mark SVG")
    parser.add_argument("brand", help="Brand name (e.g. SPRINTZ)")
    parser.add_argument("outdir", nargs="?", default="./brand-assets", help="Output directory")
    parser.add_argument("--erode", type=float, default=0.975, help="Optical erosion scale factor for dark mode (default: 0.975)")
    parser.add_argument("--dark-bg", default="#101B24", help="Dark mode background color")
    parser.add_argument("--dark-mark", default="#88CBD0", help="Dark mode mark color")
    args = parser.parse_args()

    files = export_asset_matrix(args.svg, args.brand, args.outdir, dark_bg=args.dark_bg, dark_mark=args.dark_mark, erode=args.erode)
    print(f"=== Exported 3-Tier Asset Matrix with Optical Compensation to {args.outdir} ===")
    for f in files:
        print(f"  • {os.path.basename(f)}")

if __name__ == "__main__":
    main()
