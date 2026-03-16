#!/usr/bin/env python3
# teamapp/scripts/map_seating.py
#
# Create Python script that reads the provided CSV and fuzzy-matches names to Django Users, outputting user-seat mapping per day
#
# Usage:
#   python teamapp/scripts/map_seating.py --csv /path/to/Puestos oficina - 05012026.csv [--settings teamapp.settings] [--output output.csv]
#
# Notes:
# - This script uses Django ORM. Ensure your environment has DJANGO_SETTINGS_MODULE set or pass --settings.
# - Fuzzy matching is implemented with difflib and accent/case-insensitive normalization.
# - The input seating CSV format is expected to have columns: Room,Lunes,Martes,Miércoles,Jueves,Viernes[,Sábado,Domingo]
#   and each row represents a single seat in a room (Room name repeated for each capacity unit).


import csv
import os
import sys
import unicodedata

# Ensure project root is on sys.path for 'teamapp' package resolution
CURRENT_FILE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(CURRENT_FILE_DIR))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# Fallback to stdlib difflib for fuzzy matching (no external deps)
import difflib


# ---------------------------
# Utility functions
# ---------------------------

def normalize_text(s: str) -> str:
    """
    Normalize text for fuzzy matching:
    - Lowercase
    - Strip leading/trailing spaces
    - Remove accents
    - Collapse internal multiple spaces
    """
    s = s.strip().lower()
    # Remove accents
    s = ''.join(
        c for c in unicodedata.normalize('NFD', s)
        if unicodedata.category(c) != 'Mn'
    )
    # Normalize spaces
    s = ' '.join(s.split())
    return s


def best_fuzzy_match(target: str, candidates: Dict[str, object]) -> Tuple[Optional[str], Optional[object], float]:
    """
    Find best fuzzy match using difflib.SequenceMatcher ratio against normalized keys.

    Returns: (matched_key, value, score)
    - If no reasonable match found, returns (None, None, 0.0)
    """
    if not target:
        return None, None, 0.0

    target_n = normalize_text(target)
    best_key = None
    best_val = None
    best_score = 0.0

    # Use difflib's ratio for similarity in [0,1]
    for key_n, val in candidates.items():
        score = difflib.SequenceMatcher(None, target_n, key_n).ratio()
        if score > best_score:
            best_score = score
            best_key = key_n
            best_val = val

    return best_key, best_val, best_score


# ---------------------------
# Django bootstrap
# ---------------------------




# ---------------------------
# Data models
# ---------------------------

@dataclass
class UserRecord:
    id: int
    first_name: str
    last_name: str
    email: str

    @property
    def full_name(self) -> str:
        full = f"{self.first_name} {self.last_name}".strip()
        return ' '.join(full.split())  # collapse spaces


# ---------------------------
# Repository
# ---------------------------

def load_users() -> List[UserRecord]:
    """
    Load active users from Django's auth User model.
    """
    from django.contrib.auth import get_user_model  # noqa: WPS433 (late import)
    User = get_user_model()
    qs = User.objects.filter(is_active=True).only("id", "first_name", "last_name", "email")
    users = [
        UserRecord(
            id=u.id,
            first_name=u.first_name or "",
            last_name=u.last_name or "",
            email=u.email or "",
        )
        for u in qs
    ]
    return users


def build_user_index(users: List[UserRecord]) -> Dict[str, UserRecord]:
    """
    Build normalized keys for fuzzy matching:
    - full name
    - email local part (before @)
    - alternate forms without last name or without first name (to help partial matches)
    """
    idx: Dict[str, UserRecord] = {}

    for u in users:
        full = normalize_text(u.full_name)
        if full:
            idx[full] = u

        # Email local part
        if u.email and "@" in u.email:
            local = normalize_text(u.email.split("@", 1)[0])
            if local:
                idx[local] = u

        # First name only
        fn = normalize_text(u.first_name)
        ln = normalize_text(u.last_name)

        if fn:
            idx[fn] = u
        if ln:
            idx[ln] = u

        # Combined variants (help names with middle names)
        if fn and ln:
            idx[f"{fn} {ln}"] = u
            idx[f"{ln} {fn}"] = u

    return idx


# ---------------------------
# Seating CSV parsing
# ---------------------------

DEFAULT_DAY_COLUMNS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

def read_seating_csv(path: str) -> Tuple[List[str], List[Dict[str, str]]]:
    """
    Read seating CSV. Returns (columns, rows) where rows are dicts.
    Assumes first line is header.
    """
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        rows = [row for row in reader]
    return cols, rows


# ---------------------------
# Mapping generation
# ---------------------------

def map_seating(
    seating_rows: List[Dict[str, str]],
    user_idx: Dict[str, UserRecord],
    day_columns: Optional[List[str]] = None,
    min_score: float = 0.72,  # reasonable threshold; adjust as needed
) -> List[Dict[str, object]]:
    """
    Produce seat mapping:
    For each row (seat in a room) and each day column, map the Excel name to a UserRecord via fuzzy match.
    """
    day_columns = day_columns or DEFAULT_DAY_COLUMNS

    result: List[Dict[str, object]] = []
    for seat_i, row in enumerate(seating_rows, start=1):
        room_name = (row.get("Room") or "").strip()
        if not room_name:
            # Skip filler/empty rows
            continue

        for day in day_columns:
            excel_name = (row.get(day) or "").strip()
            if not excel_name or excel_name == "-":
                # No assignment on that seat/day
                continue

            # Attempt fuzzy match
            matched_key, matched_user, score = best_fuzzy_match(excel_name, user_idx)

            payload = {
                "room": room_name,
                "seat_index": seat_i,  # seat index within the CSV order for that room
                "day": day,
                "excel_name": excel_name,
                "matched_user_id": matched_user.id if matched_user else None,
                "matched_user_full_name": matched_user.full_name if matched_user else None,
                "matched_user_email": matched_user.email if matched_user else None,
                "score": round(score, 4),
                "accepted": bool(matched_user and score >= min_score),
            }
            result.append(payload)

    return result


# ---------------------------
# Output writing
# ---------------------------

def write_output_csv(path: Optional[str], mappings: List[Dict[str, object]]) -> None:
    """
    Write mappings to CSV. If path is None, write to stdout.
    """
    fieldnames = [
        "room",
        "seat_index",
        "day",
        "excel_name",
        "matched_user_id",
        "matched_user_full_name",
        "matched_user_email",
        "score",
        "accepted",
    ]

    if path:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(mappings)
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(mappings)


# ---------------------------
# Main
# ---------------------------

def get_user_seating_map(csv_path: str, min_score: float = 1.0, days: Optional[List[str]] = None) -> Dict[int, List[str]]:
    """
    Return a mapping { user_id: [rooms...] } for all active users.
    - csv_path: path to the seating CSV.
    - min_score: minimum similarity score to accept a match.
    - days: optional list of day column names to consider. If None, autodetect from CSV header.
    """
    # Load users and build index
    users = load_users()
    user_idx = build_user_index(users)

    # Read seating CSV
    cols, rows = read_seating_csv(csv_path)

    # Determine day columns
    if days is not None:
        day_columns = [d for d in days if d in cols]
    else:
        day_columns = [c for c in DEFAULT_DAY_COLUMNS if c in cols]

    # Initialize result for all users
    result: Dict[int, List[str]] = {u.id: [] for u in users}

    # Compute mappings
    mappings = map_seating(
        seating_rows=rows,
        user_idx={normalize_text(k): v for k, v in user_idx.items()},
        day_columns=day_columns,
        min_score=min_score,
    )

    # Aggregate rooms per user (unique list of room names)
    for m in mappings:
        if m.get("accepted"):
            uid = m.get("matched_user_id")
            room = m.get("room")
            if uid is not None and room:
                rooms_list = result.get(uid)
                if room not in rooms_list:
                    rooms_list.append(room)

    return result


def return_persons_info(file_name: str) -> Dict[int, List[str]]:
    """
    Wrapper to maintain existing call sites.
    Returns { user_id: [rooms...] } for all active users.
    """
    return get_user_seating_map(file_name)
