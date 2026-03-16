import json
from pathlib import Path

from django.contrib.auth.models import User
from dashboard import models as db_models


def json_info(output_filename="users_info.json"):
    users = User.objects.filter(is_active=True)
    colaborators = (
        db_models.Colaborator.objects.filter(user__in=users)
        .prefetch_related("position", "position__area_fk", "company")
    )

    days_str = ["monday", "tuesday", "wednesday", "thursday", "friday"]
    all_user_info = []

    for colaborator in colaborators:
        company = colaborator.company.all().first()
        position = colaborator.position.all().first()

        if colaborator.number_of_days == 0:
            continue

        all_user_info.append(
            {
                "first_name": colaborator.user.first_name,
                "last_name": colaborator.user.last_name,
                "company": company.name if company else None,
                "position": position.name if position else None,
                "area": position.area_fk.name
                if position and position.area_fk
                else None,
                "days": [d for d in days_str if getattr(colaborator, d, False)],
                "presencial_days": colaborator.number_of_days,
                "place": str(colaborator.place) if colaborator.place else None
            }
        )

    # Guarda el archivo "local" en el mismo directorio desde el que ejecutas el script
    output_path = Path.cwd() / output_filename
    output_path.write_text(
        json.dumps(all_user_info, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return str(output_path)
