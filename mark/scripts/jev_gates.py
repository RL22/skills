#!/usr/bin/env python3
"""
jev_gates.py - TypeSafe System One Semantic Gates for LogoCraft.
Wraps Jev System One judgments (anti-cliché, tribe-shape fit, generator routing)
with graceful deterministic fallback when Jev is offline.
"""

import os
import sys
import json
import subprocess
import argparse

JEV_ROUTER_BIN = os.environ.get("JEV_ROUTER_BIN", os.path.expanduser("~/.local/bin/jev-router"))

def call_jev(scenario: str, task: str, state: dict) -> dict:
    """Call installed jev-router or return None if unavailable."""
    if not os.path.exists(JEV_ROUTER_BIN):
        return None
    
    cmd = [
        JEV_ROUTER_BIN,
        "--scenario", scenario,
        "--task", task,
        "--state", json.dumps(state),
        "--mode", "shadow"
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if res.returncode == 0 and res.stdout.strip():
            return json.loads(res.stdout)
    except Exception:
        pass
    return None

def is_literal_cliche(concept: str, industry: str) -> dict:
    """Evaluate whether concept relies on a tired, literal industry cliché."""
    jev_res = call_jev("risk_check", f"Evaluate literal cliché for {industry}", {"concept": concept, "industry": industry})
    if jev_res and "is_cliche" in jev_res:
        return jev_res

    # Deterministic Heuristic Fallback
    cliches = {
        "dental": ["tooth", "teeth", "molar", "smile", "sparkle"],
        "sports": ["baseball", "football", "basketball", "soccer ball", "running man"],
        "real_estate": ["roof", "chimney", "house outline", "key", "door"],
        "tech": ["circuit", "gear", "binary", "lightbulb", "brain"],
        "legal": ["scales", "gavel", "pillar", "column"],
        "finance": ["dollar sign", "coin", "bull", "bear", "stock arrow"]
    }
    
    concept_lower = concept.lower()
    matched_cliches = []
    for ind, tropes in cliches.items():
        if ind in industry.lower():
            for t in tropes:
                if t in concept_lower:
                    matched_cliches.append(t)

    is_cliche = len(matched_cliches) > 0
    return {
        "is_cliche": is_cliche,
        "confidence": 0.9 if is_cliche else 0.8,
        "matched_tropes": matched_cliches,
        "advice": (
            f"Concept contains literal tropes ({', '.join(matched_cliches)}). Abstract into an emotional gesture or word-pairing."
            if is_cliche else "Concept is abstract and non-cliché."
        )
    }

def audit_shape_tribe_fit(shape: str, tribe: str) -> dict:
    """Evaluate whether geometric silhouette clashes with audience psychology."""
    jev_res = call_jev("risk_check", f"Evaluate shape fit for tribe: {tribe}", {"shape": shape, "tribe": tribe})
    if jev_res and "is_aligned" in jev_res:
        return jev_res

    # Deterministic Heuristic Fallback
    incompatibilities = [
        ("shield", ["youth", "playful", "casual", "toy", "creative agency"]),
        ("sharp", ["pediatric", "wellness", "meditation", "organic", "elderly"]),
        ("circle", ["combat sports", "extreme athletics", "high-frequency trading"]),
    ]
    shape_lower = shape.lower()
    tribe_lower = tribe.lower()

    conflicts = []
    for s_kw, bad_tribes in incompatibilities:
        if s_kw in shape_lower:
            for bt in bad_tribes:
                if bt in tribe_lower:
                    conflicts.append(f"{s_kw} clashes with {bt}")

    is_aligned = len(conflicts) == 0
    return {
        "is_aligned": is_aligned,
        "risk_factor": 0.85 if not is_aligned else 0.1,
        "conflicts": conflicts,
        "advice": (
            f"Shape conflict detected: {', '.join(conflicts)}. Switch geometry per shape-psychology.md."
            if not is_aligned else "Geometry matches tribal audience expectations."
        )
    }

def route_generator(brief: str) -> dict:
    """Determine optimal AI image generation engine or deterministic code."""
    jev_res = call_jev("route", f"Route logo generator for brief: {brief}", {"brief": brief})
    if jev_res and "target_engine" in jev_res:
        return jev_res

    # Deterministic Fallback
    brief_lower = brief.lower()
    if any(k in brief_lower for k in ["text", "typography", "monogram", "wordmark", "letters", "exact name"]):
        engine = "gpt"
        rationale = "Brief prioritizes exact typography and glyph alignment."
    elif any(k in brief_lower for k in ["pure geometric", "hexagon", "golden ratio", "circles only", "grid"]):
        engine = "pure_svg"
        rationale = "Brief is purely geometric; best executed via programmatic-brand-assets."
    else:
        engine = "gemini"
        rationale = "Brief focuses on dynamic silhouette and gesture; best executed via Nano Banana / Gemini."

    return {
        "target_engine": engine,
        "rationale": rationale
    }

def main():
    parser = argparse.ArgumentParser(description="TypeSafe System One Semantic Gates for LogoCraft")
    subparsers = parser.add_subparsers(dest="gate", help="Gate to run")

    p_cliche = subparsers.add_parser("anti-cliche")
    p_cliche.add_argument("--concept", required=True, help="Proposed concept description")
    p_cliche.add_argument("--industry", required=True, help="Brand industry")

    p_fit = subparsers.add_parser("tribe-fit")
    p_fit.add_argument("--shape", required=True, help="Proposed shape (e.g. sharp chevron, shield)")
    p_fit.add_argument("--tribe", required=True, help="Audience tribe (e.g. playful toy buyers)")

    p_route = subparsers.add_parser("route")
    p_route.add_argument("--brief", required=True, help="Brief or prompt string")

    args = parser.parse_args()

    if args.gate == "anti-cliche":
        res = is_literal_cliche(args.concept, args.industry)
    elif args.gate == "tribe-fit":
        res = audit_shape_tribe_fit(args.shape, args.tribe)
    elif args.gate == "route":
        res = route_generator(args.brief)
    else:
        parser.print_help()
        sys.exit(1)

    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
