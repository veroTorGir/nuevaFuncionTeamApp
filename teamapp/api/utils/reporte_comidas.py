import pandas as pd
from api.utils import time_management
from django.db.models import Case , Count, When, Sum, IntegerField, F
from django.db.models.functions import Coalesce, Concat, Cast
from django.db.models import Value
from dashboard import models


def generate(date_from, date_to, company_obj: models.Company=None):
    # NOTE: La cuenta de las comidas se toma desde el primer dia del mes
    # date_from = '2023-05-26'
    # date_to = '2023-06-09'


    # NOTE: Es posible que el primer día de la semana no coincida con el primer dia del mes
    # Se toma una semana antes
    # first_day_of_week = '2023-05-22'

    # NOTE: Encontrar cual es el primer día de la semana de la fecha inicial dada (date_from)
    first_day_of_week = time_management.get_first_day_of_week(date_from)
    
    # Filtrar por Compañia
    if company_obj:
        schedule_query = models.Schedule.objects.filter(
            first_day_of_week__gte=first_day_of_week,
            colaborator__user__is_active=True,
            colaborator__company=company_obj
        )
    else:
        schedule_query = models.Schedule.objects.filter(
            first_day_of_week__gte=first_day_of_week,
            colaborator__user__is_active=True
        )

    schedule_query = schedule_query.values(
        'colaborator'
    ).annotate(
        total_breakfast=(
            Count(Case(When(monday__day__gte=date_from, monday__day__lte=date_to, monday__breakfast=True,  then=1)))+
            Count(Case(When(monday__day__gte=date_from, monday__day__lte=date_to, monday__breakfast_vegan=True, then=1)))+
            Count(Case(When(tuesday__day__gte=date_from, tuesday__day__lte=date_to, tuesday__breakfast=True, then=1)))+
            Count(Case(When(tuesday__day__gte=date_from, tuesday__day__lte=date_to, tuesday__breakfast_vegan=True, then=1)))+
            Count(Case(When(wednesday__day__gte=date_from, wednesday__day__lte=date_to, wednesday__breakfast=True, then=1)))+
            Count(Case(When(wednesday__day__gte=date_from, wednesday__day__lte=date_to, wednesday__breakfast_vegan=True, then=1)))+
            Count(Case(When(thursday__day__gte=date_from, thursday__day__lte=date_to, thursday__breakfast=True, then=1)))+
            Count(Case(When(thursday__day__gte=date_from, thursday__day__lte=date_to, thursday__breakfast_vegan=True, then=1)))+
            Count(Case(When(friday__day__gte=date_from, friday__day__lte=date_to, friday__breakfast=True, then=1)))+
            Count(Case(When(friday__day__gte=date_from, friday__day__lte=date_to, friday__breakfast_vegan=True, then=1)))
            # Count(Case(When(saturday__day__gte=date_from, saturday__day__lte=date_to, saturday__breakfast=True, then=1)))+
            # Count(Case(When(saturday__day__gte=date_from, saturday__day__lte=date_to, saturday__breakfast_vegan=True, then=1)))
            # Count(Case(When(sunday__day__gte=date_from, sunday__day__lte=date_to, sunday__breakfast=True, then=1)))+
            # Count(Case(When(sunday__day__gte=date_from, sunday__day__lte=date_to, sunday__breakfast_vegan=True, then=1)))
        ),
        total_lunch=(
            Count(Case(When(monday__day__gte=date_from, monday__day__lte=date_to, monday__lunch=True, then=1)))+
            Count(Case(When(monday__day__gte=date_from, monday__day__lte=date_to, monday__lunch_vegan=True, then=1)))+
            Count(Case(When(tuesday__day__gte=date_from, tuesday__day__lte=date_to, tuesday__lunch=True, then=1)))+
            Count(Case(When(tuesday__day__gte=date_from, tuesday__day__lte=date_to, tuesday__lunch_vegan=True, then=1)))+
            Count(Case(When(wednesday__day__gte=date_from, wednesday__day__lte=date_to, wednesday__lunch=True, then=1)))+
            Count(Case(When(wednesday__day__gte=date_from, wednesday__day__lte=date_to, wednesday__lunch_vegan=True, then=1)))+
            Count(Case(When(thursday__day__gte=date_from, thursday__day__lte=date_to, thursday__lunch=True, then=1)))+
            Count(Case(When(thursday__day__gte=date_from, thursday__day__lte=date_to, thursday__lunch_vegan=True, then=1)))+
            Count(Case(When(friday__day__gte=date_from, friday__day__lte=date_to, friday__lunch=True, then=1)))+
            Count(Case(When(friday__day__gte=date_from, friday__day__lte=date_to, friday__lunch_vegan=True, then=1)))
            # Count(Case(When(saturday__day__gte=date_from, saturday__day__lte=date_to, saturday__lunch=True, then=1)))+
            # Count(Case(When(saturday__day__gte=date_from, saturday__day__lte=date_to, saturday__lunch_vegan=True, then=1)))+
            # Count(Case(When(sunday__day__gte=date_from, sunday__day__lte=date_to, sunday__lunch=True, then=1)))+
            # Count(Case(When(sunday__day__gte=date_from, sunday__day__lte=date_to, sunday__lunch_vegan=True, then=1)))
        ),
        total_dinner=(
            Count(Case(When(monday__day__gte=date_from, monday__day__lte=date_to, monday__dinner=True, then=1)))+
            Count(Case(When(monday__day__gte=date_from, monday__day__lte=date_to, monday__dinner_vegan=True, then=1)))+
            Count(Case(When(tuesday__day__gte=date_from, tuesday__day__lte=date_to, tuesday__dinner=True, then=1)))+
            Count(Case(When(tuesday__day__gte=date_from, tuesday__day__lte=date_to, tuesday__dinner_vegan=True, then=1)))+
            Count(Case(When(wednesday__day__gte=date_from, wednesday__day__lte=date_to, wednesday__dinner=True, then=1)))+
            Count(Case(When(wednesday__day__gte=date_from, wednesday__day__lte=date_to, wednesday__dinner_vegan=True, then=1)))+
            Count(Case(When(thursday__day__gte=date_from, thursday__day__lte=date_to, thursday__dinner=True, then=1)))+
            Count(Case(When(thursday__day__gte=date_from, thursday__day__lte=date_to, thursday__dinner_vegan=True, then=1)))+
            Count(Case(When(friday__day__gte=date_from, friday__day__lte=date_to, friday__dinner=True, then=1)))+
            Count(Case(When(friday__day__gte=date_from, friday__day__lte=date_to, friday__dinner_vegan=True, then=1)))
            # Count(Case(When(saturday__day__gte=date_from, saturday__day__lte=date_to, saturday__dinner=True, then=1)))+
            # Count(Case(When(saturday__day__gte=date_from, saturday__day__lte=date_to, saturday__dinner_vegan=True, then=1)))+
            # Count(Case(When(sunday__day__gte=date_from, sunday__day__lte=date_to, sunday__dinner=True, then=1)))+
            # Count(Case(When(sunday__day__gte=date_from, sunday__day__lte=date_to, sunday__dinner_vegan=True, then=1)))
        ),
    ).annotate(
        full_name=Concat(F('colaborator__user__first_name'), Value(' '), F('colaborator__user__last_name')),
        document_type=F('colaborator__document_type'),
        document_number=F('colaborator__document_number'),
        company_name=F('colaborator__company__name')
    ).values(
        'full_name',
        'document_type',
        'document_number',
        'company_name',
        'total_breakfast',
        'total_lunch',
        'total_dinner'
    )

    return schedule_query


def generate_df(date_from, date_to, company_obj: models.Company=None):
    schedule_query = generate(date_from, date_to, company_obj)

    df = pd.DataFrame(schedule_query)
    df['date_from'] = [str(date_from)]*schedule_query.count()
    df['date_to'] = [str(date_to)]*schedule_query.count()
    df = df[
        [
            'full_name',
            'document_type',
            'document_number',
            'company_name',
            'total_breakfast',
            'total_lunch',
            'total_dinner',
            'date_from',
            'date_to',
        ]
    ]

    return df


def accumulated_food_account(date):
    schedule_day_agg = models.ScheduleDay.objects.filter(
        day=date
    ).aggregate(
        total_b=Coalesce(Sum(Cast('breakfast', output_field=IntegerField())), 0),
        total_bv=Coalesce(Sum(Cast('breakfast_vegan', output_field=IntegerField())), 0),
        total_l=Coalesce(Sum(Cast('lunch', output_field=IntegerField())), 0),
        total_lv=Coalesce(Sum(Cast('lunch_vegan', output_field=IntegerField())), 0),
        total_d=Coalesce(Sum(Cast('dinner', output_field=IntegerField())), 0),
        total_dv=Coalesce(Sum(Cast('dinner_vegan', output_field=IntegerField())), 0),
    )

    return schedule_day_agg