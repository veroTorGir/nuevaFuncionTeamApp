import factory

from dashboard.tests.factories import ColaboratorFactory


class StoreFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'store.Store'
        django_get_or_create = ('name',)

    name = factory.Sequence(lambda x: f'Tienda {x}')
    is_active = True


class ProductFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'store.Product'
        django_get_or_create = ('name',)

    name = factory.Sequence(lambda x: f'Producto {x}')


class StockFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'store.Stock'
        django_get_or_create = ('store', 'product')

    store = factory.SubFactory(StoreFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = factory.Faker('random_int', min=5, max=50)
    cost = 500    # $5.00 en centavos
    value = 1000  # $10.00 en centavos


class BalanceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = 'store.Balance'
        django_get_or_create = ('colaborator',)

    colaborator = factory.SubFactory(ColaboratorFactory)
    user = factory.LazyAttribute(lambda o: o.colaborator.user)
    value = 50000  # $500.00 en centavos — suficiente para varias compras
