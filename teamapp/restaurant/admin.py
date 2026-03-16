from django.contrib import admin
from restaurant import models as restaurant_models


@admin.register(restaurant_models.Report)
class Report(admin.ModelAdmin):
    list_display = [
        'id',
        'company',
        'date_from',
        'date_to',
        'spread_sheet_url_shared',
        'created_at',
        'updated_at',
        'output_type',
        'admin',
    ]
    list_filter = [
        'output_type',
        'company',
        'date_from',
        'date_to',
    ]



@admin.register(restaurant_models.FoodCaller)
class FoodCaller(admin.ModelAdmin):
    list_display = [
        'id',
        'admin',
        'food_type',
        'created_at',
        'updated_at',
    ]


@admin.register(restaurant_models.FoodRequestLimit)
class FoodRequestLimit(admin.ModelAdmin):
    list_display = [
        'id',
        'company',
        'food_type',
        'day',
        'hour_limit',
        'hour_reminder',
        'created_at',
        'updated_at',
    ]
    list_filter = [
        'company',
        'food_type',
        'day',
    ]
    raw_id_fields = [
        'company',
    ]


@admin.register(restaurant_models.FoodTransfer)
class FoodTransfer(admin.ModelAdmin):
    list_display = [
        'id',
        'from_colaborator',
        'to_colaborator',
        'food_type',
        'date',
        'status',
        'created_at',
    ]
    list_filter = [
        'status',
        'food_type',
        'date',
    ]
    raw_id_fields = [
        'from_colaborator',
        'to_colaborator',
        'from_schedule_day',
        'to_schedule_day',
    ]