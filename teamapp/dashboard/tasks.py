from typing import List, Optional, Tuple
import io
import logging

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from teamapp.celery import app
from dashboard import models as dashboard_models
from api.utils import discord as discord_utils
from schedule_employees.try_schedule import OfficeAllocationService, SolverConfig


logger = logging.getLogger(__name__)


def _generate_schedule_excel_bytes() -> Tuple[bytes, str]:
    """
    Generate the schedule allocation and return the Excel file bytes and a suggested filename.
    """
    service = OfficeAllocationService(config=SolverConfig())
    result = service.solve()

    if result is None:
        raise ValueError("No se encontró una solución factible para el horario.")

    allocation, room_places = result
    excel_file_path = service.write_allocation_to_excel(allocation, room_places)

    # Read file into bytes and return
    with open(excel_file_path, "rb") as f:
        excel_bytes = f.read()

    # Provide a consistent filename
    filename = "horario.xlsx"
    return excel_bytes, filename


def _get_collaborators_with_discord_ids(colaborator_ids: List[int]) -> List[dashboard_models.Colaborator]:
    """
    Retrieve collaborators by IDs that have a non-empty discord_id.
    """
    qs = dashboard_models.Colaborator.objects.filter(pk__in=colaborator_ids)
    qs = qs.exclude(discord_id__isnull=True).exclude(discord_id__exact="")
    return list(qs)


@app.task(bind=True, max_retries=3, default_retry_delay=30)
def generate_schedule_and_dm(self, colaborator_ids: List[int]) -> dict:
    """
    Celery task:
    - Generates the schedule (Excel) once
    - Sends a Discord DM with the Excel attachment to each selected collaborator by their discord_id

    Returns a report dict with successes and failures.
    """
    started_at = timezone.now()
    report = {
        "started_at": started_at.isoformat(),
        "total_requested": len(colaborator_ids or []),
        "total_with_discord": 0,
        "success": 0,
        "failures": [],
    }

    try:
        collaborators = _get_collaborators_with_discord_ids(colaborator_ids or [])
        report["total_with_discord"] = len(collaborators)

        if not collaborators:
            logger.info("No collaborators with discord_id provided. Aborting DM send.")
            return report

        excel_bytes, filename = _generate_schedule_excel_bytes()

        # Send DM to each collaborator
        for collaborator in collaborators:
            try:
                resp = discord_utils.dm_user_with_file(
                    user_id=str(collaborator.discord_id),
                    content="Se ha generado un nuevo horario. Revisa el archivo adjunto.",
                    file_bytes=excel_bytes,
                    filename=filename,
                )
                if getattr(resp, "ok", False):
                    report["success"] += 1
                else:
                    logger.warning("Discord DM send returned non-ok for collaborator_id=%s status=%s", collaborator.id, getattr(resp, "status_code", None))
                    report["failures"].append({"collaborator_id": collaborator.id, "reason": f"HTTP {getattr(resp, 'status_code', 'unknown')}"})
            except Exception as e:
                logger.exception("Failed to send DM to collaborator_id=%s: %s", collaborator.id, e)
                report["failures"].append({"collaborator_id": collaborator.id, "reason": str(e)})

        report["finished_at"] = timezone.now().isoformat()
        return report

    except Exception as exc:
        logger.exception("Error generating schedule or sending DMs: %s", exc)
        try:
            self.retry(exc=exc)
        except Exception:
            # If retry scheduling itself fails, just return a failure report
            report["finished_at"] = timezone.now().isoformat()
            report["task_error"] = str(exc)
            return report


@app.task(bind=True, max_retries=3, default_retry_delay=30)
def generate_schedule(self) -> dict:
    """
    Celery task:
    - Only generates the schedule and returns metadata.
      Useful for kicking off a long-running schedule computation without sending DMs.

    Returns a dict with status metadata.
    """
    started_at = timezone.now()
    result = {"started_at": started_at.isoformat(), "status": "pending"}

    try:
        _ = _generate_schedule_excel_bytes()  # Generate once to validate it can be created
        result["status"] = "ok"
        result["finished_at"] = timezone.now().isoformat()
        return result
    except Exception as exc:
        logger.exception("Error generating schedule: %s", exc)
        try:
            self.retry(exc=exc)
        except Exception:
            result["status"] = "failed"
            result["finished_at"] = timezone.now().isoformat()
            result["error"] = str(exc)
            return result


@app.task(bind=True, max_retries=3, default_retry_delay=30)
def send_schedule_dm(self, colaborator_ids: List[int], excel_bytes: bytes, filename: Optional[str] = "horario.xlsx") -> dict:
    """
    Celery task:
    - Receives already-generated Excel bytes and sends DMs to selected collaborators.

    Returns a report dict with successes and failures.
    """
    started_at = timezone.now()
    report = {
        "started_at": started_at.isoformat(),
        "total_requested": len(colaborator_ids or []),
        "total_with_discord": 0,
        "success": 0,
        "failures": [],
        "filename": filename or "horario.xlsx",
    }

    try:
        collaborators = _get_collaborators_with_discord_ids(colaborator_ids or [])
        report["total_with_discord"] = len(collaborators)

        if not collaborators:
            logger.info("No collaborators with discord_id provided. Aborting DM send.")
            return report

        for c in collaborators:
            try:
                resp = discord_utils.dm_user_with_file(
                    user_id=str(c.discord_id),
                    content="Se ha generado un nuevo horario. Revisa el archivo adjunto.",
                    file_bytes=excel_bytes,
                    filename=report["filename"],
                )
                if getattr(resp, "ok", False):
                    report["success"] += 1
                else:
                    logger.warning("Discord DM send returned non-ok for collaborator_id=%s status=%s", c.id, getattr(resp, "status_code", None))
                    report["failures"].append({"colaborator_id": c.id, "reason": f"HTTP {getattr(resp, 'status_code', 'unknown')}"})
            except Exception as e:
                logger.exception("Failed to send DM to collaborator_id=%s: %s", c.id, e)
                report["failures"].append({"colaborator_id": c.id, "reason": str(e)})

        report["finished_at"] = timezone.now().isoformat()
        return report

    except Exception as exc:
        logger.exception("Error sending DMs: %s", exc)
        try:
            self.retry(exc=exc)
        except Exception:
            report["finished_at"] = timezone.now().isoformat()
            report["task_error"] = str(exc)
            return report
