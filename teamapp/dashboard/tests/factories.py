import factory

from authentication.tests.factories import UserFactory  # noqa: F401 — re-exportado para conveniencia


class CompanyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Company'
        django_get_or_create = ('name',)

    name = factory.Sequence(lambda x: f'Empresa {x}')
    web_page = factory.Faker('url')
    logo = factory.django.ImageField(color='blue')


class AreaFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Area'
        django_get_or_create = ('name',)

    name = factory.Sequence(lambda x: f'Area {x}')


class PositionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Position'
        django_get_or_create = ('name',)

    name = factory.Sequence(lambda x: f'Cargo {x}')
    area_fk = factory.SubFactory(AreaFactory)


class CountryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Country'
        django_get_or_create = ('name',)

    name = factory.Faker('country')


class DepartmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Department'
        django_get_or_create = ('name',)

    name = factory.Faker('state')
    country = factory.SubFactory(CountryFactory)
    postal_code = factory.Faker('postcode')


class PlaceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Place'
        django_get_or_create = ('name',)

    name = factory.Faker('city')
    department = factory.SubFactory(DepartmentFactory)
    postal_code = factory.Faker('postcode')


class ScheduleRoomFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.ScheduleRoom'

    name = factory.Sequence(lambda x: f'Sala {x}')
    picture = factory.django.ImageField(color='green')
    capacity = factory.Faker('random_int', min=4, max=20)
    order = factory.Sequence(lambda x: float(x))


class ColaboratorFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'dashboard.Colaborator'
        django_get_or_create = ('user',)

    user = factory.SubFactory(UserFactory)
    phone = factory.Sequence(lambda x: f'31500{x:05d}')
    birthday = factory.Faker('date_of_birth', minimum_age=18, maximum_age=65)
    document_number = factory.Sequence(lambda x: f'1000{x:06d}')

    @factory.post_generation
    def company(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for company_i in extracted:
                self.company.add(company_i)
        else:
            self.company.add(CompanyFactory())

    @factory.post_generation
    def position(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for position_i in extracted:
                self.position.add(position_i)

    @factory.post_generation
    def rooms(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for room in extracted:
                self.rooms.add(room)
