import factory
from django.contrib.auth import models as auth_models
from authentication.models import PermittedCollaboratorEmail


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = auth_models.User
        django_get_or_create = ('username',)

    username = factory.Sequence(lambda x: f'usuario{x}')
    email = factory.Sequence(lambda x: f'usuario{x}@unergy.io')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    password = factory.PostGenerationMethodCall('set_password', 'usuario1234')


class PermittedCollaboratorEmailFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PermittedCollaboratorEmail
        django_get_or_create = ('email',)

    email = factory.Sequence(lambda x: f'usuario{x}@unergy.io')
