from dashboard import models as dashboard_models
from datetime import datetime
from django.contrib.auth import models as auth_models
from django.db.models import Q


def validate_ownership_and_istoday(user_obj: auth_models.User, date_now: datetime, schedule_day_obj: dashboard_models.ScheduleDay):

    # Validaciones
    owner = False
    is_today = False

    # Buscar el horario de la semana actual
    schedule_obj = dashboard_models.Schedule.objects.filter(
        Q(monday=schedule_day_obj)
        | Q(tuesday=schedule_day_obj)
        | Q(wednesday=schedule_day_obj)
        | Q(thursday=schedule_day_obj)
        | Q(friday=schedule_day_obj)
        | Q(saturday=schedule_day_obj)
        | Q(sunday=schedule_day_obj)
    )

    # Habilita cambio de objeto Schedule cuando es owner o superusuario
    if not user_obj.is_superuser:
        schedule_obj = schedule_obj.filter(colaborator__user=user_obj)
        

    # Si existe al menos uno ya se validó que es el usuario o es un superusuario
    if schedule_obj:
        owner = True

        # Validar que la fecha que quiere editar es la de hoy
        first_day_of_week = schedule_obj[0].first_day_of_week
        delta_days = (date_now.date() - first_day_of_week).days

        if 0 <= delta_days <= 6:
            is_today = True
        
    return owner, is_today



