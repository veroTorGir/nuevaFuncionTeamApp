import csv
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from django.contrib.auth.models import User
from django.db.models import Q
from ortools.sat.python import cp_model

from dashboard import models as db_models

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday"]
ORDERED_DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday"]

EXCLUDED_ROOM_NAMES = ["Virtual", "Solé", "Gandalf", "Hamaca"]

DAY_HEADER_MAP = {
    "monday": "Lunes",
    "tuesday": "Martes",
    "wednesday": "Miércoles",
    "thursday": "Jueves",
    "friday": "Viernes",
}


@dataclass(frozen=True)
class SolverConfig:
    time_limit_s: float = 10
    seed: Optional[int] = None
    team_key: str = "area"  # "area" | "company" | "position"
    team_weight: int = 3
    attendance_weight: int = 20
    num_search_workers: int = 8
    exclude_room_names: List[str] | None = None

    def __post_init__(self):
        if self.exclude_room_names is None:
            object.__setattr__(self, "exclude_room_names", EXCLUDED_ROOM_NAMES)


class OfficeAllocationService:
    def __init__(self, config: SolverConfig = SolverConfig()):
        self.config = config

    def export_users_info_json(self, output_filename: str = "users_info.json") -> str:
        users = User.objects.filter(is_active=True)
        colaborators = (
            db_models.Colaborator.objects.filter(user__in=users)
            .prefetch_related("position", "position__area_fk", "company", "rooms")
        )

        all_user_info = []

        for c in colaborators:
            if c.number_of_days == 0:
                continue

            company = c.company.all().first()
            position = c.position.all().first()
            rooms = c.rooms.exclude(name__in=self.config.exclude_room_names)

            all_user_info.append(
                {
                    "first_name": c.user.first_name,
                    "last_name": c.user.last_name,
                    "company": company.name if company else None,
                    "position": position.name if position else None,
                    "area": (
                        position.area_fk.name
                        if position and position.area_fk
                        else None
                    ),
                    "days": [d for d in DAYS if getattr(c, d, False)],
                    "max_presencial_days": c.number_of_days,
                    "min_presencial_days": max(c.number_of_days - 1, 0),
                    "rooms": [[room.name] for room in rooms],
                }
            )

        output_path = Path.cwd() / output_filename
        output_path.write_text(
            json.dumps(all_user_info, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return str(output_path)

    def solve(self) -> Optional[Dict[str, Dict[str, List[str]]]]:
        """
        Returns:
          allocation[day][room_name] = [full_name1, full_name2, ...]
        """
        model = cp_model.CpModel()
        rng = random.Random(self.config.seed)

        colaborators = list(self.get_employees_qs())
        rooms = list(self.get_rooms_qs().only("id", "name", "capacity"))

        if not colaborators:
            raise ValueError("No colaborators found.")
        if not rooms:
            raise ValueError("No rooms found.")

        room_ids = [room.id for room in rooms]
        room_capacity_by_id = {room.id: int(room.capacity) for room in rooms}
        room_name_by_id = {room.id: room.name for room in rooms}

        eligibles = self._build_eligible(colaborators, room_ids)
        if not eligibles:
            raise ValueError("No eligible collaborators (after filtering rooms/days).")

        employee_ids = [eligible["id"] for eligible in eligibles]

        # Variables: assignment[(emp_id, day, room_id)] in {0,1}
        assignment = {}
        for eligible in eligibles:
            emp_id = eligible["id"]
            for day in DAYS:
                for room_id in room_ids:
                    assignment[(emp_id, day, room_id)] = model.NewBoolVar(
                        f"assign_{emp_id}_{day}_{room_id}"
                    )

        self._add_employee_constraints(model, eligibles, assignment, room_ids)
        self._add_room_capacity_constraints(
            model,
            employee_ids,
            assignment,
            room_ids,
            room_capacity_by_id,
        )

        attendance_terms = self._build_attendance_terms(
            rng, eligibles, assignment, room_ids
        )
        cohesion_terms = self._build_cohesion_terms(
            model, eligibles, assignment, room_ids
        )

        model.Maximize(sum(attendance_terms) + sum(cohesion_terms))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = float(self.config.time_limit_s)
        solver.parameters.num_search_workers = int(self.config.num_search_workers)
        solver.parameters.random_seed = int(
            self.config.seed
            if self.config.seed is not None
            else rng.randint(1, 1_000_000)
        )
        solver.parameters.search_branching = cp_model.RANDOMIZED_SEARCH

        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return None

        # Build output
        allocation = {
            day: {room_name_by_id[rid]: [] for rid in room_ids} for day in DAYS
        }
        colab_by_id = {elegible["id"]: elegible["obj"] for elegible in eligibles}

        for day in DAYS:
            for room_id in room_ids:
                for emp_id in employee_ids:
                    if solver.Value(assignment[(emp_id, day, room_id)]) == 1:
                        c = colab_by_id[emp_id]
                        full_name = (
                            f"{c.user.first_name} {c.user.last_name}".strip()
                            or str(emp_id)
                        )
                        allocation[day][room_name_by_id[room_id]].append(full_name)

        return allocation

    def write_allocation_excel_like_csv(
        self,
        allocation: Dict[str, Dict[str, List[str]]],
        output_path: str,
        *,
        room_order: Optional[List[str]] = None,
        include_empty_rooms: bool = False,
    ) -> str:
        rooms = set()
        for day in ORDERED_DAYS:
            rooms.update((allocation.get(day) or {}).keys())

        if room_order:
            ordered_rooms = [r for r in room_order if r in rooms]
            ordered_rooms += sorted(rooms - set(ordered_rooms))
        else:
            ordered_rooms = sorted(rooms)

        header = ["Room"] + [DAY_HEADER_MAP[d] for d in ORDERED_DAYS]
        out_rows: List[List[str]] = [header]

        for room in ordered_rooms:
            max_len = 0
            for day in ORDERED_DAYS:
                max_len = max(max_len, len((allocation.get(day) or {}).get(room, [])))

            if max_len == 0 and not include_empty_rooms:
                continue

            for i in range(max_len):
                row = [room]
                for day in ORDERED_DAYS:
                    people = (allocation.get(day) or {}).get(room, [])
                    row.append(people[i] if i < len(people) else "")
                out_rows.append(row)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(out_rows)

        return output_path

    # -------------------------
    # QuerySets
    # -------------------------
    def get_employees_qs(self):
        users = User.objects.filter(is_active=True)
        return (
            db_models.Colaborator.objects.filter(user__in=users, schedule_user=True)
            .prefetch_related(
                "position",
                "position__area_fk",
                "company",
                "rooms",
            )
        )

    def get_rooms_qs(self):
        return (
            db_models.ScheduleRoom.objects.exclude(
                Q(capacity__lt=1)
                | Q(capacity__isnull=True)
                | Q(name__in=self.config.exclude_room_names)
            )
            .order_by("order")
        )

    # -------------------------
    # Internal helpers
    # -------------------------
    @staticmethod
    def normalize_var(s: str) -> str:
        return "".join(ch if ch.isalnum() else "_" for ch in str(s))

    def _get_team(self, colaborator) -> str:
        position = colaborator.position.exclude(name="Líderes").first()
        if self.config.team_key == "company":
            company = colaborator.company.all().first()
            return company.name if company else "unknown"
        if self.config.team_key == "position":
            return position.name if position else "unknown"
        area = position.area_fk if position else None
        return area.name if area else "unknown"

    def _build_eligible(self, colaborators, room_ids):
        eligible = []
        room_ids_set = set(room_ids)

        for colaborator in colaborators:
            if not colaborator.number_of_days:
                continue

            allowed_rooms_qs = colaborator.rooms.exclude(name__in=self.config.exclude_room_names)
            allowed_room_ids = set(
                allowed_rooms_qs.filter(id__in=room_ids_set).values_list("id", flat=True)
            )
            if not allowed_room_ids:
                continue

            allowed_days = {day for day in DAYS if getattr(colaborator, day, False)}
            if not allowed_days:
                continue

            eligible.append(
                {
                    "obj": colaborator,
                    "id": colaborator.id,
                    "allowed_days": allowed_days,
                    "allowed_room_ids": allowed_room_ids,
                    "min_days": 1,
                    "max_days": min(int(colaborator.number_of_days), 5),
                    "team": self._get_team(colaborator),
                }
            )

        return eligible

    def _add_employee_constraints(self, model, elegibles, assignment, room_ids):
        for elegible in elegibles:
            emp_id = elegible["id"]
            allowed_days = elegible["allowed_days"]
            allowed_room_ids = elegible["allowed_room_ids"]
            min_days = int(elegible["min_days"])
            max_days = int(elegible["max_days"])

            for day in DAYS:
                model.Add(
                    sum(assignment[(emp_id, day, rid)] for rid in room_ids) <= 1
                )

            total_days_in_office = sum(
                assignment[(emp_id, day, rid)] for day in DAYS for rid in room_ids
            )
            model.Add(total_days_in_office >= min_days)
            model.Add(total_days_in_office <= max_days)

            for day in DAYS:
                if day not in allowed_days:
                    for rid in room_ids:
                        model.Add(assignment[(emp_id, day, rid)] == 0)

            for rid in room_ids:
                if rid not in allowed_room_ids:
                    for day in DAYS:
                        model.Add(assignment[(emp_id, day, rid)] == 0)

    @staticmethod
    def _add_room_capacity_constraints(
        model,
        employee_ids,
        assignment,
        room_ids,
        room_capacity_by_id,
    ):
        for day in DAYS:
            for rid in room_ids:
                cap = room_capacity_by_id[rid]
                model.Add(
                    sum(assignment[(emp_id, day, rid)] for emp_id in employee_ids)
                    <= cap
                )

    def _build_attendance_terms(self, rng, elegibles, assignment, room_ids):
        employee_ids = [elegible["id"] for elegible in elegibles]
        return [
            assignment[(emp_id, day, rid)]
            * (self.config.attendance_weight + rng.randint(1, 10))
            for emp_id in employee_ids
            for day in DAYS
            for rid in room_ids
        ]

    def _build_cohesion_terms(self, model, elegibles, assignment, room_ids):
        cohesion_terms = []

        team_to_employee_ids = {}
        for elegible in elegibles:
            team_to_employee_ids.setdefault(elegible["team"], []).append(elegible["id"])

        for team, members in team_to_employee_ids.items():
            if len(members) < 2:
                continue

            for a in range(len(members)):
                i = members[a]
                for b in range(a + 1, len(members)):
                    j = members[b]
                    for day in DAYS:
                        for rid in room_ids:
                            y = model.NewBoolVar(
                                f"cohesion_{self.normalize_var(team)}_{i}_{j}_{day}_{rid}"
                            )
                            model.Add(y <= assignment[(i, day, rid)])
                            model.Add(y <= assignment[(j, day, rid)])
                            model.Add(
                                y
                                >= assignment[(i, day, rid)]
                                + assignment[(j, day, rid)]
                                - 1
                            )
                            cohesion_terms.append(y * int(self.config.team_weight))

        return cohesion_terms
