from datetime import timedelta
import secrets
import string
from django.utils import timezone


def generate_tracking_id(model_class, prefix: str = "NGR") -> str:
    """
    Generate a unique tracking ID like NGR-2026-A8K92.
    Checks the database so collisions never happen.
    """
    year = timezone.now().year
    alphabet = string.ascii_uppercase + string.digits

    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(5))
        tracking_id = f"{prefix}-{year}-{code}"
        if not model_class.objects.filter(tracking_id=tracking_id).exists():
            return tracking_id


def calculate_sla_deadline(category, start_time=None):
    """
    Calculate SLA deadline using category.default_sla_hours.
    Falls back to 48 hours if default_sla_hours is missing or <= 0.
    """
    base_time = start_time or timezone.now()
    sla_hours = getattr(category, "default_sla_hours", None)

    if sla_hours is None or sla_hours <= 0:
        sla_hours = 48

    return base_time + timedelta(hours=int(sla_hours))


def get_sla_status(complaint, now=None) -> str:
    """
    Return SLA status for a complaint:
    - 'resolved' if already resolved/closed
    - 'overdue' if deadline has passed
    - 'at_risk' if less than 25% of SLA window remains
    - 'on_track' otherwise
    """
    current_time = now or timezone.now()
    status_val = (getattr(complaint, "status", "") or "").lower()

    if status_val in {"resolved", "closed"}:
        return "resolved"

    deadline = getattr(complaint, "sla_deadline", None)
    if not deadline:
        return "on_track"

    if current_time >= deadline:
        return "overdue"

    created_at = getattr(complaint, "created_at", None)
    if created_at and deadline > created_at:
        total_duration = deadline - created_at
        remaining_duration = deadline - current_time
        if remaining_duration <= total_duration * 0.25:
            return "at_risk"

    return "on_track"


def is_complaint_overdue(complaint, now=None) -> bool:
    """Boolean helper for quick templates/views checks."""
    return get_sla_status(complaint, now=now) == "overdue"