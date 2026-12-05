#!/usr/bin/env python3
"""
scout_profile_status.py - Environment & Authentication Status Checker for scout.

Inspects persistent Chrome profiles (~/.config/chrome-agent/profiles/),
developer tooling (gh CLI, python3), and DuckDB storage to report platform readiness.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

PROFILES_ROOT = Path.home() / ".config" / "chrome-agent" / "profiles"
DEFAULT_DB_PATH = Path.home() / ".config" / "chrome-agent" / "job_search_network.duckdb"
KNOWN_PROFILES = ["linkedin", "twitter", "instagram", "youtube", "gmail"]


def check_chrome_profile(name: str) -> Dict[str, Any]:
    """Inspect a Chrome profile directory for disk usage and active cookie jars."""
    profile_dir = PROFILES_ROOT / name
    if not profile_dir.is_dir():
        return {
            "name": name,
            "exists": False,
            "size_mb": 0.0,
            "cookies_saved": False,
            "status": "Not Configured",
            "path": str(profile_dir),
        }

    try:
        total_bytes = sum(f.stat().st_size for f in profile_dir.glob("**/*") if f.is_file())
        size_mb = round(total_bytes / (1024 * 1024), 1)
    except Exception:
        size_mb = 0.0

    cookies_found = (
        (profile_dir / "Default" / "Network" / "Cookies").exists()
        or (profile_dir / "Default" / "Cookies").exists()
    )

    return {
        "name": name,
        "exists": True,
        "size_mb": size_mb,
        "cookies_saved": cookies_found,
        "status": "Active (Cookies Present)" if cookies_found else "Dir Exists (No Cookies)",
        "path": str(profile_dir),
    }


def check_all_chrome_profiles() -> List[Dict[str, Any]]:
    """Inspect all known and discovered profiles."""
    results = []
    seen = set()

    for name in KNOWN_PROFILES:
        results.append(check_chrome_profile(name))
        seen.add(name)

    if PROFILES_ROOT.is_dir():
        for extra in sorted(PROFILES_ROOT.iterdir()):
            if extra.is_dir() and extra.name not in seen:
                results.append(check_chrome_profile(extra.name))
                seen.add(extra.name)

    return results


def check_gh_cli() -> Dict[str, Any]:
    """Check availability and authentication state of the GitHub CLI."""
    gh_path = shutil.which("gh")
    if not gh_path:
        return {
            "installed": False,
            "path": None,
            "version": None,
            "authenticated": False,
            "account": None,
            "status": "Not Installed",
        }

    version_str = None
    try:
        proc = subprocess.run(["gh", "--version"], capture_output=True, text=True, timeout=5)
        if proc.returncode == 0:
            version_str = proc.stdout.splitlines()[0]
    except Exception:
        pass

    auth_ok = False
    account_name = None
    try:
        proc = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True, timeout=5)
        auth_output = proc.stdout + proc.stderr
        if proc.returncode == 0:
            auth_ok = True
            for line in auth_output.splitlines():
                if "Logged in to" in line and "account" in line:
                    parts = line.strip().split()
                    for idx, p in enumerate(parts):
                        if p == "account" and idx + 1 < len(parts):
                            account_name = parts[idx + 1]
                            break
    except Exception:
        pass

    return {
        "installed": True,
        "path": gh_path,
        "version": version_str,
        "authenticated": auth_ok,
        "account": account_name,
        "status": f"Authenticated ({account_name})" if auth_ok else "Not Authenticated",
    }


def check_python_env() -> Dict[str, Any]:
    """Check python3 environment and required library bindings."""
    has_duckdb = False
    duckdb_ver = None
    try:
        import duckdb
        has_duckdb = True
        duckdb_ver = getattr(duckdb, "__version__", "unknown")
    except ImportError:
        pass

    has_selectolax = False
    try:
        import selectolax
        has_selectolax = True
    except ImportError:
        pass

    return {
        "executable": sys.executable,
        "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "duckdb": {"available": has_duckdb, "version": duckdb_ver},
        "selectolax": {"available": has_selectolax},
    }


def check_duckdb_storage() -> Dict[str, Any]:
    """Check DuckDB database existence and draft count."""
    db_file = DEFAULT_DB_PATH
    if not db_file.exists():
        return {
            "path": str(db_file),
            "exists": False,
            "draft_count": 0,
            "total_actions": 0,
            "status": "Missing",
        }

    draft_count = 0
    total_actions = 0
    try:
        import duckdb
        con = duckdb.connect(str(db_file), read_only=True)
        tables = [t[0] for t in con.execute("SHOW TABLES").fetchall()]
        if "engagement_actions" in tables:
            total_actions = con.execute("SELECT COUNT(*) FROM engagement_actions").fetchone()[0]
            draft_count = con.execute(
                "SELECT COUNT(*) FROM engagement_actions WHERE status = 'drafted'"
            ).fetchone()[0]
        con.close()
    except Exception:
        pass

    return {
        "path": str(db_file),
        "exists": True,
        "draft_count": draft_count,
        "total_actions": total_actions,
        "status": f"Ready ({draft_count} drafts queued)",
    }


def compute_platform_readiness(
    profiles: List[Dict[str, Any]],
    gh_info: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    """Compute high-level readiness matrix across the 6 supported platforms."""
    profile_map = {p["name"]: p for p in profiles}

    return {
        "linkedin": {
            "ready": profile_map.get("linkedin", {}).get("cookies_saved", False),
            "auth_type": "Chrome Profile (CDP)",
            "setup_cmd": "profile_manager.py setup linkedin --url https://www.linkedin.com/login --check feed",
        },
        "twitter": {
            "ready": profile_map.get("twitter", {}).get("cookies_saved", False),
            "auth_type": "Chrome Profile (CDP)",
            "setup_cmd": "profile_manager.py setup twitter --url https://x.com/login --check home",
        },
        "youtube": {
            "ready": profile_map.get("youtube", {}).get("cookies_saved", False),
            "auth_type": "Chrome Profile / Public DOM",
            "setup_cmd": "profile_manager.py setup youtube --url https://www.youtube.com --check feed",
        },
        "instagram": {
            "ready": profile_map.get("instagram", {}).get("cookies_saved", False),
            "auth_type": "Chrome Profile (CDP Mobile)",
            "setup_cmd": "profile_manager.py setup instagram --url https://www.instagram.com/accounts/login/ --check direct",
        },
        "github": {
            "ready": gh_info.get("authenticated", False),
            "auth_type": "gh CLI (OAuth / Keyring)",
            "setup_cmd": "gh auth login",
        },
        "reddit": {
            "ready": True,
            "auth_type": "Public JSON / CDP",
            "setup_cmd": "N/A (Public JSON endpoints active)",
        },
    }


def print_cli_report(
    profiles: List[Dict[str, Any]],
    gh_info: Dict[str, Any],
    py_info: Dict[str, Any],
    db_info: Dict[str, Any],
    readiness: Dict[str, Dict[str, Any]],
) -> None:
    """Print human-readable ANSI status overview."""
    print("\n" + "=" * 76)
    print("  SCOUT SOCIAL INTELLIGENCE & NETWORK STATUS")
    print("=" * 76)

    print("\n[ Platform Readiness ]")
    print(f"{'Platform':<14} {'Status':<12} {'Auth Type':<26} {'Setup / Command'}")
    print("-" * 76)
    for plat, meta in readiness.items():
        st = "READY" if meta["ready"] else "NEEDS SETUP"
        print(f"{plat:<14} {st:<12} {meta['auth_type']:<26} {meta['setup_cmd']}")

    print("\n[ Chrome Persistent Profiles (~/.config/chrome-agent/profiles/) ]")
    print(f"{'Profile':<14} {'Size':<12} {'Cookies':<16} {'Path'}")
    print("-" * 76)
    for p in profiles:
        cookies_txt = "Yes (Active)" if p["cookies_saved"] else "No"
        print(f"{p['name']:<14} {p['size_mb']:>6.1f} MB     {cookies_txt:<16} {p['path']}")

    print("\n[ Tooling & Substrates ]")
    gh_status = f"{gh_info['status']} ({gh_info.get('version', '')})" if gh_info["installed"] else "Missing"
    print(f"  GitHub CLI (gh)  : {gh_status}")
    print(f"  Python 3         : {py_info['version']} ({py_info['executable']})")
    print(f"  DuckDB Lib       : {'Available (' + py_info['duckdb']['version'] + ')' if py_info['duckdb']['available'] else 'Missing'}")
    print(f"  Selectolax Lib   : {'Available' if py_info['selectolax']['available'] else 'Missing'}")
    print(f"  DuckDB Storage   : {db_info['status']} -> {db_info['path']}")
    print("\n" + "=" * 76 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect active Chrome profiles and platform substrates for the scout skill."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON instead of human-readable report",
    )
    args = parser.parse_args()

    profiles = check_all_chrome_profiles()
    gh_info = check_gh_cli()
    py_info = check_python_env()
    db_info = check_duckdb_storage()
    readiness = compute_platform_readiness(profiles, gh_info)

    if args.json:
        payload = {
            "platform_readiness": readiness,
            "chrome_profiles": profiles,
            "github_cli": gh_info,
            "python_env": py_info,
            "duckdb_storage": db_info,
        }
        print(json.dumps(payload, indent=2))
    else:
        print_cli_report(profiles, gh_info, py_info, db_info, readiness)


if __name__ == "__main__":
    main()
