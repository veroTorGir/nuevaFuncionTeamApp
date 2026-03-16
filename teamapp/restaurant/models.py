from django.db import models
from django.contrib import auth


class Report(models.Model):
    class OutputType(models.TextChoices):
        GSHEET = 'gsheet', 'Google Sheets'
        JSON = 'json', 'JSON'

    company = models.ForeignKey(
        'dashboard.Company',
        models.CASCADE,
        null=True,
        blank=True,
        help_text="None if the report is for all companies"
    )
    date_from = models.DateField()
    date_to = models.DateField()
    output_type = models.CharField(max_length=6, choices=OutputType.choices, default=OutputType.GSHEET)
    spread_sheet_url_shared = models.URLField(blank=True, null=True)
    dataframe_json = models.JSONField()
    google_response = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    admin = models.ForeignKey('auth.User', models.SET_NULL, null=True)


class FoodCaller(models.Model):
    class FoodType(models.TextChoices):
        BREAKFAST = 'breakfast'
        LUNCH = 'lunch'
        DINNER = 'dinner'

    admin = models.ForeignKey(auth.models.User, models.DO_NOTHING)
    food_type = models.CharField(max_length=9, choices=FoodType.choices)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class FoodRequestLimit(models.Model):
    class FoodType(models.TextChoices):
        BREAKFAST = 'breakfast'
        LUNCH = 'lunch'
        DINNER = 'dinner'

    class Day(models.TextChoices):
        MONDAY = 'monday'
        TUESDAY = 'tuesday'
        WEDNESDAY = 'wednesday'
        THURSDAY = 'thursday'
        FRIDAY = 'friday'
        SATURDAY = 'saturday'
        SUNDAY = 'sunday'

    company = models.ForeignKey('dashboard.Company', models.CASCADE)
    food_type = models.CharField(max_length=9, choices=FoodType.choices)
    day = models.CharField(max_length=9, choices=Day.choices)
    hour_limit = models.TimeField(
        help_text='Limit time to request food'
    )
    hour_reminder = models.TimeField(
        help_text='Time to send reminder to request food'
    )
    discord_webhook = models.URLField(
        help_text='Webhook to send reminders'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['company', 'food_type', 'day']


class FoodTransfer(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        VACANT = 'vacant', 'Vacant'
        TRANSFERRED = 'transferred', 'Transferred'
        CLAIMED = 'claimed', 'Claimed'
        REJECTED = 'rejected', 'Rejected'

    class FoodType(models.TextChoices):
        BREAKFAST = 'breakfast'
        BREAKFAST_VEGAN = 'breakfast_vegan'
        LUNCH = 'lunch'
        LUNCH_VEGAN = 'lunch_vegan'
        DINNER = 'dinner'
        DINNER_VEGAN = 'dinner_vegan'

    from_colaborator = models.ForeignKey(
        'dashboard.Colaborator', models.CASCADE,
        related_name='food_transfers_given'
    )
    to_colaborator = models.ForeignKey(
        'dashboard.Colaborator', models.CASCADE,
        related_name='food_transfers_received',
        null=True, blank=True
    )
    food_type = models.CharField(max_length=16, choices=FoodType.choices)
    date = models.DateField()
    status = models.CharField(max_length=11, choices=Status.choices)
    from_schedule_day = models.ForeignKey(
        'dashboard.ScheduleDay', models.CASCADE,
        related_name='food_transfers_from'
    )
    to_schedule_day = models.ForeignKey(
        'dashboard.ScheduleDay', models.CASCADE,
        related_name='food_transfers_to',
        null=True, blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        pass

    def __str__(self):
        return f"{self.from_colaborator} -> {self.to_colaborator or 'vacant'} | {self.food_type} | {self.date}"


class Ticket(models.Model):
    user = models.ForeignKey(auth.models.User, models.DO_NOTHING)
    date_time = models.DateTimeField(auto_created=True)
    breakfast = models.IntegerField(default=0)
    lunch = models.IntegerField(default=0)
    dinner = models.IntegerField(default=0)


class TicketTransaction(models.Model):
    BREAKFAST = 1
    LUNCH = 2
    DINNER = 3
    ticket = models.ForeignKey(Ticket, models.CASCADE)
    type = models.IntegerField(choices=[
        (BREAKFAST, 'Breakfast'),
        (LUNCH, 'Lunch'),
        (DINNER, 'Dinner')
    ])
    quantity = models.IntegerField()