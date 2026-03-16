from api.utils import time_management
from dashboard import models as dashboard_models
from django.contrib.auth import models as auth_models
from django.utils import timezone
from restaurant import models as restaurant_models


def validate(company_id: int, day_name: str, today: timezone.datetime, food_type: str):
    """Query the FoodRequestLimit model to check if the food can be requested

    Args:
        company_id (int): company id of the collaborator
        day_name (str): day name of today. monday, tuesday, wednesday, thursday, friday, saturday, sunday
        today (timezone.datetime): today date
        food_type (str): food type. breakfast, lunch, dinner

    Returns:
        bool: True if the food can be requested, False otherwise
    """

    food_request_limit_query = restaurant_models.FoodRequestLimit.objects.filter(
        company=company_id,
        day=day_name,
        food_type=food_type,
        hour_limit__gte=today.strftime('%H:%M'),
    )

    if not food_request_limit_query.exists():
        return False

    return True


def is_past_food_limit(company_id: int, day_name: str, today: timezone.datetime, food_type: str):
    """Check if the food request limit time has already passed.
    This is the inverse of validate() - returns True when the limit has passed,
    meaning the food can be transferred or left vacant.

    Args:
        company_id (int): company id of the collaborator
        day_name (str): day name of today
        today (timezone.datetime): today datetime
        food_type (str): food type (breakfast, lunch, dinner)

    Returns:
        bool: True if the limit has passed (food can be transferred), False otherwise
    """
    return not validate(company_id, day_name, today, food_type)


def get_schedule_day_change(schedule_day_obj: dashboard_models.ScheduleDay, schedule_day_data: dict):
    """Get the changes between the schedule_day_obj and the schedule_day_data
    
    Args:
        schedule_day_obj (dashboard_models.ScheduleDay): schedule day object
        schedule_day_data (dict): schedule day data
            {
                "breakfast": bool,
                "breakfast_vegan": bool,
                "lunch": bool,
                "lunch_vegan": bool,
                "dinner": bool,
                "dinner_vegan": bool
            }

    Returns:
        dict: schedule day change
            {
                "breakfast": bool,
                "breakfast_vegan": bool,
                "lunch": bool,
                "lunch_vegan": bool,
                "dinner": bool,
                "dinner_vegan": bool
            }
    """
    schedule_day_change = {}

    for key, value in schedule_day_data.items():
        if getattr(schedule_day_obj, key) != value:
            schedule_day_change[key] = value

    return schedule_day_change


def can_the_food_be_requested(company_obj: dashboard_models.Company, schedule_day_obj: dashboard_models.ScheduleDay, schedule_day_data: dict):
    """Check if the food can be requested

    Args:
        company_obj (dashboard_models.Company): company object
        schedule_day_obj (dashboard_models.ScheduleDay): schedule day object
        schedule_day_data (dict): schedule day data
            {
                "breakfast": bool,
                "breakfast_vegan": bool,
                "lunch": bool,
                "lunch_vegan": bool,
                "dinner": bool,
                "dinner_vegan": bool
            }

    Returns:
        bool: True if the food can be requested, False otherwise

    """
    schedule_day_change: dict = get_schedule_day_change(schedule_day_obj, schedule_day_data)

    # Today
    today = timezone.localtime(timezone.now(), timezone=timezone.get_current_timezone())
    day_name = today.strftime('%A').lower()

    for key, _ in schedule_day_change.items():
        # NOTE: "key" can to be:
        # breakfast
        # breakfast_vegan
        # lunch
        # lunch_vegan
        # dinner
        # dinner_vegan
        #
        # We need to remove the "_vegan" part
        key_clean = key.split('_')[0]

        if not validate(company_obj.id, day_name, today, key_clean):
            return False

    return True
