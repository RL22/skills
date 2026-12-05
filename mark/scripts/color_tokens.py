#!/usr/bin/env python3
"""
color_tokens.py - Deterministic Color Contrast Solver & Token Generator.
Calculates WCAG contrast ratios, Hidden Anchor grounding, and exports light/dark CSS tokens.
"""

import sys
import re
import math
import argparse

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

def normalize_hex(hex_code: str) -> str:
    """Validate and normalize hex color to standard #RRGGBB uppercase format."""
    match = HEX_RE.match(hex_code.strip())
    if not match:
        raise ValueError(f"Invalid hex color '{hex_code}'. Must be 3 or 6 hex digits (e.g. #0A2540 or #FFF).")
    raw = match.group(1)
    if len(raw) == 3:
        raw = "".join(c * 2 for c in raw)
    return f"#{raw.upper()}"

def hex_to_rgb(hex_code: str) -> tuple[int, int, int]:
    """Convert hex string to (R, G, B) tuple."""
    normalized = normalize_hex(hex_code)
    raw = normalized.lstrip("#")
    return tuple(int(raw[i:i+2], 16) for i in (0, 2, 4))

def relative_luminance(r: int, g: int, b: int) -> float:
    """Compute W3C relative luminance from 8-bit sRGB (WCAG 2.2 spec)."""
    vals = []
    for c in (r, g, b):
        sc = c / 255.0
        # W3C WCAG 2.2 threshold is 0.04045
        vals.append(sc / 12.92 if sc <= 0.04045 else ((sc + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]

def contrast_ratio(lum1: float, lum2: float) -> float:
    """Calculate WCAG contrast ratio between two relative luminances."""
    l_bright = max(lum1, lum2)
    l_dark = min(lum1, lum2)
    return (l_bright + 0.05) / (l_dark + 0.05)

def audit_hidden_anchor(colors: list[str]) -> dict:
    """
    Audit brand color system for a 'Hidden Anchor' (Will Paterson principle).
    Multi-color or vibrant marks feel ungrounded without a deep, desaturated anchor (Y <= 0.18)
    and adequate tonal depth (dY >= 0.35).
    """
    if not colors:
        raise ValueError("Palette cannot be empty")

    norm_colors = [normalize_hex(c) for c in colors]
    luminances = {}
    for c in norm_colors:
        r, g, b = hex_to_rgb(c)
        luminances[c] = relative_luminance(r, g, b)

    min_color = min(luminances, key=luminances.get)
    min_lum = luminances[min_color]
    max_color = max(luminances, key=luminances.get)
    max_lum = luminances[max_color]
    lum_delta = max_lum - min_lum

    # Grounding threshold: at least one tone must have Y <= 0.18
    has_anchor = min_lum <= 0.18

    # Tonal depth threshold for multi-color palettes: dY >= 0.35
    has_depth = (len(norm_colors) <= 1) or (lum_delta >= 0.35)

    is_grounded = has_anchor and has_depth

    recommendation = []
    if not has_anchor:
        recommendation.append(f"Floating Mark Warning: Lacks a deep anchor (darkest is {min_color} with Y={min_lum:.3f} > 0.18). Add an anchor tone like #101B24.")
    if len(norm_colors) > 1 and not has_depth:
        recommendation.append(f"Low Tonal Depth: Delta luminance is {lum_delta:.3f} (min recommended: 0.35). Accent and anchor tones are too close in luminance.")
    if is_grounded:
        recommendation.append(f"Palette is anchored by {min_color} (Y={min_lum:.3f} <= 0.18) with tonal depth dY={lum_delta:.3f}.")

    return {
        "is_grounded": is_grounded,
        "has_anchor": has_anchor,
        "has_depth": has_depth,
        "anchor_color": min_color,
        "anchor_luminance": round(min_lum, 4),
        "brightest_color": max_color,
        "brightest_luminance": round(max_lum, 4),
        "tonal_depth_delta": round(lum_delta, 4),
        "recommendation": " ".join(recommendation)
    }

def evaluate_brand_palette(primary_hex: str, secondary_hex: str = None) -> dict:
    """Evaluate contrast and generate CSS tokens with hidden anchor audit."""
    p_norm = normalize_hex(primary_hex)
    r, g, b = hex_to_rgb(p_norm)
    lum = relative_luminance(r, g, b)
    
    contrast_on_white = contrast_ratio(lum, 1.0)
    contrast_on_black = contrast_ratio(lum, 0.0)

    # WCAG AA requires 4.5:1 for normal text, 3.0:1 for large graphical components
    aa_white = contrast_on_white >= 3.0
    aa_black = contrast_on_black >= 3.0

    palette = [p_norm]
    s_norm = None
    if secondary_hex:
        s_norm = normalize_hex(secondary_hex)
        palette.append(s_norm)

    anchor_audit = audit_hidden_anchor(palette)

    css_tokens = [
        ":root {",
        f"  --brand-primary: {p_norm};",
        f"  --brand-primary-rgb: {r}, {g}, {b};",
        f"  --brand-on-light: {'#000000' if contrast_on_white < 3.0 else p_norm};",
        f"  --brand-on-dark: {'#FFFFFF' if contrast_on_black < 3.0 else p_norm};",
    ]
    if s_norm:
        sr, sg, sb = hex_to_rgb(s_norm)
        css_tokens.extend([
            f"  --brand-secondary: {s_norm};",
            f"  --brand-secondary-rgb: {sr}, {sg}, {sb};",
        ])
    css_tokens.append(f"  --brand-anchor: {anchor_audit['anchor_color']};")
    css_tokens.append("}")

    return {
        "primary": p_norm,
        "luminance": round(lum, 4),
        "contrast_on_white": round(contrast_on_white, 2),
        "contrast_on_black": round(contrast_on_black, 2),
        "passes_light_mode": aa_white,
        "passes_dark_mode": aa_black,
        "anchor_audit": anchor_audit,
        "css_tokens": "\n".join(css_tokens)
    }

def main():
    parser = argparse.ArgumentParser(description="Deterministic Color Contrast Solver with Hidden Anchor Audit")
    parser.add_argument("primary", help="Primary brand hex color (e.g. #0055FF)")
    parser.add_argument("secondary", nargs="?", help="Optional secondary brand hex color")
    args = parser.parse_args()

    results = evaluate_brand_palette(args.primary, args.secondary)
    print(f"=== Color Contrast Audit for {results['primary']} ===")
    print(f"Contrast on White (#FFF): {results['contrast_on_white']}:1 ({'PASS' if results['passes_light_mode'] else 'FAIL'})")
    print(f"Contrast on Black (#000): {results['contrast_on_black']}:1 ({'PASS' if results['passes_dark_mode'] else 'FAIL'})")
    print(f"\n=== Hidden Anchor Audit ===")
    print(f"Grounded:       {'YES' if results['anchor_audit']['is_grounded'] else 'NO'}")
    print(f"Anchor Tone:    {results['anchor_audit']['anchor_color']} (Luminance: {results['anchor_audit']['anchor_luminance']})")
    print(f"Tonal Delta:    {results['anchor_audit']['tonal_depth_delta']}")
    print(f"Guidance:       {results['anchor_audit']['recommendation']}")
    print("\n--- Generated CSS Design Tokens ---")
    print(results["css_tokens"])

if __name__ == "__main__":
    main()
