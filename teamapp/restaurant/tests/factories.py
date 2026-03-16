import datetime
import factory

from dashboard.tests.factories import CompanyFactory


class FoodRequestLimitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'restaurant.FoodRequestLimit'
        django_get_or_create = ('company', 'food_type', 'day')

    company = factory.SubFactory(CompanyFactory)
    food_type = factory.Iterator(['breakfast', 'lunch', 'dinner'])
    day = factory.Iterator(['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'])
    hour_limit = datetime.time(10, 0)
    hour_reminder = datetime.time(9, 0)
    discord_webhook = factory.Faker('url')
