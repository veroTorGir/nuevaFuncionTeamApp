from django.db.models import F
from dashboard import models


models.Colaborator.objects.all().update(
    company=models.Company.objects.get(pk=1)
)

models.Colaborator.objects.all().update(
    number_of_days=(
        F('monday') +
        F('tuesday') +
        F('wednesday') +
        F('thursday') +
        F('friday') +
        F('saturday') +
        F('sunday')
    )
)

