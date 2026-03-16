from api.utils import discord as utils_discord
from django.utils import timezone
from restaurant import models as restaurant_models
from teamapp.celery import app


@app.task
def food_discord_reminder(company_id: int, food_type: str):
    today = timezone.localtime(timezone.now())
    day = today.strftime('%A').lower()

    food_request_limit_query = restaurant_models.FoodRequestLimit.objects.filter(
        company=company_id,
        day=day,
        food_type=food_type,
        hour_reminder__gte=today.strftime('%H:%M'),
        hour_reminder__lt=(today + timezone.timedelta(hours=1)).strftime('%H:%M'),
    )

    report = []
    for food_request_limit in food_request_limit_query:
        if food_request_limit.food_type == 'breakfast':
            food_type = 'Desayuno'
        elif food_request_limit.food_type == 'lunch':
            food_type = 'Almuerzo'
        else:
            food_type = 'Cena'

        company_obj = food_request_limit.company

        message = (
            f":mushroom: {company_obj.discord_tag} recordatorio para pedir **{food_type}**\n\n"
            f"{company_obj.discord_emoji} **Equipo**:                   {company_obj.name}\n"
            f":clock: **Hora limite**:          Hasta las {food_request_limit.hour_limit.strftime('%H:%M')}"
        )
        
        report.append({
            'company': company_obj.name,
            'food_type': food_request_limit.food_type,
            'day': str(food_request_limit.day),
            'hour_limit': str(food_request_limit.hour_limit),
            'hour_reminder': str(food_request_limit.hour_reminder),
            'discord_webhook': food_request_limit.discord_webhook,
            'message': message,
        })
        utils_discord.notification(content=message, webhook_url=food_request_limit.discord_webhook)

    return report


@app.task
def cleanup_expired_food_transfers():
    """Limpiar transferencias de días anteriores:
    - Vacantes: devolver la comida al colaborador original
    - Pendientes por aceptar: eliminar sin devolver (la comida nunca se movió)
    """
    today = timezone.localtime(timezone.now()).date()
    expired = restaurant_models.FoodTransfer.objects.filter(date__lt=today)

    restored_count = 0
    deleted_count = 0

    # Vacantes no reclamadas: devolver la comida al colaborador original
    vacant_transfers = expired.filter(
        status=restaurant_models.FoodTransfer.Status.VACANT
    )
    for transfer in vacant_transfers:
        schedule_day = transfer.from_schedule_day
        setattr(schedule_day, transfer.food_type, True)
        schedule_day.save()
        restored_count += 1

    # Pendientes: la comida nunca se movió del origen, solo borrar el registro
    pending_count, _ = expired.filter(
        status=restaurant_models.FoodTransfer.Status.PENDING
    ).delete()

    # Vacantes ya restauradas: eliminar el registro
    vacant_deleted, _ = expired.filter(
        status=restaurant_models.FoodTransfer.Status.VACANT
    ).delete()

    # Transferred, Claimed y Rejected se conservan para análisis de datos

    return {
        'restored_vacant': restored_count,
        'deleted_pending': pending_count,
        'deleted_vacant': vacant_deleted,
    }