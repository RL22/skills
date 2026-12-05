#!/usr/bin/env python3
"""
audit_silhouette.py - Deterministic Silhouette & Node Complexity Auditor.
Evaluates monochrome invariant and detects AI sludge in SVG logo marks.
"""

import sys
import os
import re
import argparse
import xml.etree.ElementTree as ET

def count_svg_nodes(svg_path: str) -> int:
    """Count path command points to measure geometric complexity."""
    with open(svg_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Extract all path d attributes
    path_data = re.findall(r'd="([^"]+)"', content)
    total_commands = 0
    for d in path_data:
        # Match SVG path commands (M, C, S, Q, T, L, H, V, A, Z)
        commands = re.findall(r'[MmLlHhVvCcSsQqTtAaZz]', d)
        total_commands += len(commands)
    return total_commands

def audit_silhouette(svg_path: str, max_nodes: int = 180) -> dict:
    """Run full silhouette health audit."""
    if not os.path.exists(svg_path):
        return {"pass": False, "error": f"File {svg_path} not found"}

    node_count = count_svg_nodes(svg_path)
    
    # Check for color contamination (monochrome check)
    with open(svg_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Detect gradients, filters, or non-monochrome hex colors
    has_gradients = bool(re.search(r'<(linearGradient|radialGradient|filter)', content, re.I))
    
    # Extract hex colors
    colors = re.findall(r'#(?:[0-9a-fA-F]{3}){1,2}\b', content)
    non_mono_colors = [c for c in colors if c.lower() not in {"#000", "#000000", "#fff", "#ffffff"}]

    is_sludge = node_count > max_nodes
    is_pure_monochrome = (not has_gradients) and (len(non_mono_colors) == 0)

    passed = (not is_sludge) and is_pure_monochrome

    return {
        "pass": passed,
        "node_count": node_count,
        "max_nodes_allowed": max_nodes,
        "is_pure_monochrome": is_pure_monochrome,
        "has_gradients": has_gradients,
        "non_monochrome_colors": list(set(non_mono_colors)),
        "recommendation": (
            "Mark is clean and production-ready." if passed else
            "Reduce geometric complexity or strip color/gradient fills to pass monochrome baseline."
        )
    }

def main():
    parser = argparse.ArgumentParser(description="Deterministic Silhouette & Node Complexity Auditor")
    parser.add_argument("svg", help="Path to SVG file")
    parser.add_argument("--max-nodes", type=int, default=180, help="Maximum allowed path nodes before sludge flag")
    args = parser.parse_args()

    results = audit_silhouette(args.svg, max_nodes=args.max_nodes)
    print(f"=== Silhouette Audit for {os.path.basename(args.svg)} ===")
    print(f"Node Complexity Count: {results.get('node_count', 0)} / {args.max_nodes}")
    print(f"Monochrome Invariant:  {'PASS' if results.get('is_pure_monochrome') else 'FAIL'}")
    print(f"Gradient/Filter Free:  {'PASS' if not results.get('has_gradients') else 'FAIL'}")
    print(f"Overall Result:        {'PASS' if results['pass'] else 'FAIL'}")
    print(f"Guidance:              {results['recommendation']}")

    if not results["pass"]:
        sys.exit(1)

if __name__ == "__main__":
    main()
