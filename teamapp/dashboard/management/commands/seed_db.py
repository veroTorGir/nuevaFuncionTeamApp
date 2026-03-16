import datetime

from django.contrib.auth import models as auth_models
from django.core.management.base import BaseCommand

from authentication.tests.factories import PermittedCollaboratorEmailFactory
from dashboard.tests.factories import (
    AreaFactory,
    ColaboratorFactory,
    CompanyFactory,
    CountryFactory,
    DepartmentFactory,
    PlaceFactory,
    PositionFactory,
    ScheduleRoomFactory,
)
from store.tests.factories import BalanceFactory, ProductFactory, StockFactory, StoreFactory

SEED_SUPERUSER_USERNAME = 'admin'
SEED_SUPERUSER_PASSWORD = 'admin1234'
NUM_COLABORATORS = 8

FOOD_TYPES = ['breakfast', 'lunch', 'dinner']
DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']

FOOD_LIMITS = {
    'breakfast': {'hour_limit': datetime.time(7, 30), 'hour_reminder': datetime.time(7, 0)},
    'lunch':     {'hour_limit': datetime.time(10, 30), 'hour_reminder': datetime.time(10, 0)},
    'dinner':    {'hour_limit': datetime.time(15, 30), 'hour_reminder': datetime.time(15, 0)},
}

SEED_PRODUCTS = [
    {'name': 'Café', 'cost': 150, 'value': 300, 'quantity': 50},
    {'name': 'Agua', 'cost': 100, 'value': 200, 'quantity': 100},
    {'name': 'Snack', 'cost': 500, 'value': 1000, 'quantity': 30},
    {'name': 'Almuerzo', 'cost': 800, 'value': 1500, 'quantity': 20},
]


class Command(BaseCommand):
    help = 'Puebla la base de datos con datos ficticios para desarrollo y pruebas manuales'

    def add_arguments(self, parser):
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Elimina los datos previos del seed antes de volver a crearlos',
        )

    def handle(self, *args, **options):
        if options['flush']:
            self._flush()

        # ── Nivel 1: Geografía ──────────────────────────────────────────────
        country = CountryFactory(name='Colombia')
        department = DepartmentFactory(name='Cundinamarca', country=country, postal_code='110111')
        place = PlaceFactory(name='Bogotá', department=department, postal_code='110111')
        self.stdout.write(f'  Ubicación: {country.name} / {department.name} / {place.name}')

        # ── Nivel 2: Empresa e infraestructura ─────────────────────────────
        company = CompanyFactory(name='Demo Company')
        self.stdout.write(f'  Empresa: {company.name}')

        virtual_room = ScheduleRoomFactory(name='Virtual', capacity=100)
        rooms = [
            virtual_room,
            ScheduleRoomFactory(name='Sala Principal', capacity=12),
            ScheduleRoomFactory(name='Sala Foco', capacity=6),
            ScheduleRoomFactory(name='Sala Remota', capacity=20),
        ]
        self.stdout.write(f'  Salas: {", ".join(r.name for r in rooms)}')

        areas = [
            AreaFactory(name='Ingeniería'),
            AreaFactory(name='Producto'),
            AreaFactory(name='Operaciones'),
        ]
        positions = [PositionFactory(name=f'Cargo {i}', area_fk=area) for i, area in enumerate(areas)]

        # ── Nivel 3: Grupos y autenticación ────────────────────────────────
        colaborator_group, _ = auth_models.Group.objects.get_or_create(name='colaborator')

        # ── Nivel 4: Colaboradores con Schedule y Balance ───────────────────
        from api.colaborator.serializers import ColaboratorCreateProfile

        colaborators = []
        for i in range(NUM_COLABORATORS):
            col = ColaboratorFactory(
                company=[company],
                position=[positions[i % len(positions)]],
                rooms=[virtual_room],
                place=place,
            )
            col.user.groups.add(colaborator_group)
            PermittedCollaboratorEmailFactory(email=col.user.email)
            ColaboratorCreateProfile.auto_complete_profile(col)
            BalanceFactory(colaborator=col, user=col.user, value=50000)  # $500.00
            colaborators.append(col)

        self.stdout.write(f'  Colaboradores: {NUM_COLABORATORS} creados (Schedule + FoodRequestLimit + Balance $500)')

        # ── Nivel 5: Límites de comida por empresa ──────────────────────────
        from restaurant import models as restaurant_models

        discord_webhook = 'https://discord.com/api/webhooks/000000000/seed-webhook'
        created_limits = 0
        for food_type in FOOD_TYPES:
            for day in DAYS:
                _, created = restaurant_models.FoodRequestLimit.objects.get_or_create(
                    company=company,
                    food_type=food_type,
                    day=day,
                    defaults={
                        'hour_limit': FOOD_LIMITS[food_type]['hour_limit'],
                        'hour_reminder': FOOD_LIMITS[food_type]['hour_reminder'],
                        'discord_webhook': discord_webhook,
                    }
                )
                if created:
                    created_limits += 1

        self.stdout.write(f'  FoodRequestLimit (restaurant): {created_limits} creados ({len(FOOD_TYPES)} comidas × {len(DAYS)} días)')

        # ── Nivel 6: Tienda con productos y stock ───────────────────────────
        store = StoreFactory(name='Demo Store')
        for p in SEED_PRODUCTS:
            product = ProductFactory(name=p['name'])
            StockFactory(store=store, product=product, quantity=p['quantity'], cost=p['cost'], value=p['value'])

        self.stdout.write(f'  Tienda: "{store.name}" con {len(SEED_PRODUCTS)} productos')
        self.stdout.write(f'  Precios: ' + ', '.join(f'{p["name"]} ${p["value"]/100:.0f}' for p in SEED_PRODUCTS))

        # ── Superusuario ────────────────────────────────────────────────────
        superuser, created = auth_models.User.objects.get_or_create(
            username=SEED_SUPERUSER_USERNAME,
            defaults=dict(is_staff=True, is_superuser=True),
        )
        if created:
            superuser.set_password(SEED_SUPERUSER_PASSWORD)
            superuser.save()
            self.stdout.write(f'  Superusuario creado → {SEED_SUPERUSER_USERNAME} / {SEED_SUPERUSER_PASSWORD}')
        else:
            self.stdout.write(f'  Superusuario ya existe: {SEED_SUPERUSER_USERNAME}')

        self.stdout.write(self.style.SUCCESS('\nSeed completado. Flujos food request y tienda listos para pruebas.'))

    def _flush(self):
        from authentication.models import PermittedCollaboratorEmail
        from dashboard import models as dashboard_models
        from restaurant import models as restaurant_models
        from store import models as store_models

        self.stdout.write('Eliminando datos previos del seed...')

        candidates = [
            (auth_models.User.objects.filter(username=SEED_SUPERUSER_USERNAME), f'superusuario "{SEED_SUPERUSER_USERNAME}"'),
            (auth_models.User.objects.filter(username__startswith='usuario'), 'usuarios de seed (usuario*)'),
            (PermittedCollaboratorEmail.objects.filter(email__endswith='@unergy.io'), 'emails permitidos de seed'),
            (restaurant_models.FoodRequestLimit.objects.filter(company__name='Demo Company'), 'FoodRequestLimit de Demo Company'),
            (store_models.Stock.objects.filter(store__name='Demo Store'), 'stock de Demo Store'),
            (store_models.Store.objects.filter(name='Demo Store'), 'tienda Demo Store'),
            (store_models.Product.objects.filter(name__in=[p['name'] for p in SEED_PRODUCTS]), 'productos de seed'),
            (dashboard_models.Company.objects.filter(name='Demo Company'), 'empresa Demo Company'),
            (dashboard_models.Area.objects.filter(name__in=['Ingeniería', 'Producto', 'Operaciones']), 'áreas de seed'),
            (dashboard_models.ScheduleRoom.objects.filter(name__in=['Virtual', 'Sala Principal', 'Sala Foco', 'Sala Remota']), 'salas de seed'),
            (dashboard_models.Place.objects.filter(name='Bogotá'), 'lugar Bogotá'),
            (dashboard_models.Department.objects.filter(name='Cundinamarca'), 'departamento Cundinamarca'),
            (dashboard_models.Country.objects.filter(name='Colombia'), 'país Colombia'),
        ]
        for qs, label in candidates:
            try:
                count, _ = qs.delete()
                if count:
                    self.stdout.write(f'  Eliminados: {label} ({count})')
            except Exception:
                self.stdout.write(self.style.WARNING(
                    f'  No se pudo eliminar {label} (referenciado por otros datos). Se omite.'
                ))
        self.stdout.write('  Listo.\n')
