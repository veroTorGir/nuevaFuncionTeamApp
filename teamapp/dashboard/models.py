import datetime as dt
import pyotp
import uuid
from django.db import models
from django.contrib.auth import models as auth_models


class Area(models.Model):
    name = models.CharField(max_length=70)

    def __str__(self) -> str:
        return f"{self.name}"


class Colaborator(models.Model):
    class Gener(models.TextChoices):
        MASCULINO = 'masculino', 'Masculino'
        FEMENINO = 'femenino', 'Femenino'
        OTHER = 'otro', 'Otro'

    class DocumentType(models.TextChoices):
        CC = 'cc', 'Cedula de ciudadanía'
        PSRT = 'passport', 'Pasaporte'


    class RoomNumberRelatedManager(models.Manager):
        def get_queryset(self):
            return super().get_queryset().annotate(total_rooms=models.Count('rooms'))

    objects = RoomNumberRelatedManager()

    user = models.OneToOneField(auth_models.User, models.CASCADE)
    discord_id = models.CharField(
        max_length=30,
        blank=True,
        null=True,
        help_text="ID de Discord del colaborador en el servidor Oficina Virtual"
    )
    public_key = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="Dirección pública de la cuenta del colaborador en la blockchain (Suno)"
    )

    # Company info
    company = models.ManyToManyField('Company')
    position = models.ManyToManyField('Position', blank=True)
    lead_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lead_by_colaborator',
        help_text="Colaborador que lidera a este colaborador"
    )
    lead = models.BooleanField(
        default=False,
        help_text="Indica si el colaborador es lider de un equipo"
    )

    # El colaborador puede tener permiso para abrir una o varias puertas
    doors = models.ManyToManyField(
        'Door',
        blank=True,
        help_text="Puertas a las que el colaborador tiene acceso",
    )

    birthday = models.DateField()
    gender = models.CharField(
        max_length=10,
        choices=Gener.choices,
        default=Gener.OTHER,
        help_text="Género del colaborador"
    )
    document_type = models.CharField(max_length=8, choices=DocumentType.choices, default=DocumentType.CC)
    document_number = models.CharField(max_length=15) # TODO: make unique
    phone = models.CharField(max_length=10, blank=True, null=True)
    place = models.ForeignKey('Place', models.SET_NULL, null=True, blank=True)
    profile_picture = models.ImageField(upload_to='colaborator', null=True, blank=True)


    # Quantity of days that can to go to the office
    priorized = models.BooleanField(
        default=False,
        help_text="Indica si el colaborador tiene prioridad para ir a la oficina"
    )
    number_of_days = models.IntegerField(
        default=7,
        help_text="Cantidad de días que el colaborador puede ir a la oficina"
    )

    # Days that colaborator can go to the office
    monday = models.BooleanField(default=True)
    tuesday = models.BooleanField(default=True)
    wednesday = models.BooleanField(default=True)
    thursday = models.BooleanField(default=True)
    friday = models.BooleanField(default=True)
    saturday = models.BooleanField(default=True)
    sunday = models.BooleanField(default=True)

    rooms = models.ManyToManyField(
        'ScheduleRoom',
        help_text="Salas disponibles",
    )
    in_game_service = models.BooleanField(
        default=False,
        help_text="Indica si el colaborador fue registrado en el servicio de juego Ottis y Pow",
    )
    in_el_fiestas_service = models.BooleanField(
        default=False,
        help_text="Indica si el colaborador fue registrado en el servicio de El Fiestas",
    )

    schedule_user = models.BooleanField(
        default=False,
        help_text="Indica si el colaborador está activo",
    )

    class Meta:
        ordering = ['-lead']
        constraints = [
            models.CheckConstraint(
                check=models.Q(
                    number_of_days__lte=(
                    models.Case(models.When(monday=True, then=1), default=0, output_field=models.IntegerField()) +
                    models.Case(models.When(tuesday=True, then=1), default=0, output_field=models.IntegerField()) +
                    models.Case(models.When(wednesday=True, then=1), default=0, output_field=models.IntegerField()) +
                    models.Case(models.When(thursday=True, then=1), default=0, output_field=models.IntegerField()) +
                    models.Case(models.When(friday=True, then=1), default=0, output_field=models.IntegerField()) +
                    models.Case(models.When(saturday=True, then=1), default=0, output_field=models.IntegerField()) +
                    models.Case(models.When(sunday=True, then=1), default=0, output_field=models.IntegerField())
                    )
                ),
                name="number_of_days_lte_sum_of_days",
                violation_error_message='El campo "Number of days" debe ser menor o igual al numero de días marcados'
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user.get_full_name()}"


    def save(self, *args, **kwargs):
        if not self.pk and not self.public_key:  # Only for new instances without a public key
            self.public_key = self.generate_fake_public_key()
        super().save(*args, **kwargs)


    @classmethod
    def generate_fake_public_key(cls) -> str:
        """
        Generates a fake public key with a 'FAKE' prefix for new registrations.
        Returns a string in format: FAKE-UUID
        """
        return f"FAKE-{uuid.uuid4()}"


class Company(models.Model):
    name = models.CharField(max_length=50)
    web_page = models.URLField()
    discord_tag = models.CharField(max_length=50, default='@everyone')
    discord_emoji = models.CharField(max_length=50, default=':office:')
    logo = models.ImageField(upload_to='company_logo')
    primary_color = models.CharField(max_length=7, default='#000000')
    secondary_color = models.CharField(max_length=7, default='#FFFFFF')

    def __str__(self) -> str:
        return f"({self.id}) {self.name}"


class Country(models.Model):
    name = models.CharField(max_length=70)

    def __str__(self) -> str:
        return f"{self.name}"

    class Meta:
        ordering = ['name']


class Department(models.Model):
    name = models.CharField(max_length=50)
    country = models.ForeignKey('Country', models.CASCADE)
    postal_code = models.CharField(max_length=20)

    def __str__(self) -> str:
        return f"{self.country} | {self.name}"

    class Meta:
        ordering = ['country']


class Door(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(
        max_length=50,
        help_text="Nombre del dispositivo",
    )
    picture = models.ImageField(upload_to='door')
    company = models.ForeignKey('Company', models.CASCADE)

    mqtt_host = models.CharField(
        max_length=50,
        help_text="Host de conexión al servidor MQTT",
        default='mqtt.eclipseprojects.io'
    )
    mqtt_port = models.IntegerField(
        help_text="Puerto de conexión al servidor MQTT",
        default=1883
    )
    mqtt_prefix = models.CharField(
        max_length=50,
        help_text="Prefijo para el canal de comunicación. Ejemplo: 'hodoor/'. Se concatenará con el mqtt_channel",
        default='hodoor/'
    )
    mqtt_channel = models.CharField(
        max_length=50,
        help_text="Canal de comunicación. Ejemplo: 'door1'. Se concatenará con el mqtt_prefix",
        default='door1'
    )
    totp_key_new = models.BooleanField(
        help_text="Indica si se debe generar una nueva llave secreta para el TOTP (Time-based One-Time Password) del dispositivo",
        default=False
    )
    totp_key = models.CharField(
        max_length=50,
        help_text="Llave secreta para el TOTP (Time-based One-Time Password) del dispositivo. Se generará automáticamente al crear el objeto.",
    )
    totp_digits = models.IntegerField(
        help_text="Número de dígitos del TOTP",
        default=6
    )
    totp_interval = models.IntegerField(
        help_text="Intervalo de tiempo en segundos para el TOTP",
        default=30
    )


    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.company} | {self.name} | {self.mqtt_host}:{self.mqtt_port} | {self.mqtt_prefix}{self.mqtt_channel}"


    def save(self, *args, **kwargs):
        if not self.totp_key or self.totp_key_new:
            self.totp_key = pyotp.random_base32()
            self.totp_key_new = False

        super().save(*args, **kwargs)



class DoorOpenEvent(models.Model):
    door = models.ForeignKey(Door, models.CASCADE)
    colaborator = models.ForeignKey(Colaborator, models.CASCADE)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.door} | {self.colaborator} | {self.date}"


class FoodRequestLimit(models.Model):
    colaborator = models.OneToOneField(Colaborator, models.CASCADE)
    monday_breakfast = models.TimeField(default=dt.time(7, 20))
    monday_lunch = models.TimeField(default=dt.time(10, 0))
    monday_dinner = models.TimeField(default=dt.time(15, 0))
    tuesday_breakfast = models.TimeField(default=dt.time(7, 20))
    tuesday_lunch = models.TimeField(default=dt.time(10, 0))
    tuesday_dinner = models.TimeField(default=dt.time(15, 0))
    wednesday_breakfast = models.TimeField(default=dt.time(7, 20))
    wednesday_lunch = models.TimeField(default=dt.time(10, 0))
    wednesday_dinner = models.TimeField(default=dt.time(15, 0))
    thursday_breakfast = models.TimeField(default=dt.time(7, 20))
    thursday_lunch = models.TimeField(default=dt.time(10, 0))
    thursday_dinner = models.TimeField(default=dt.time(15, 0))
    friday_breakfast = models.TimeField(default=dt.time(7, 20))
    friday_lunch = models.TimeField(default=dt.time(10, 0))
    friday_dinner = models.TimeField(default=dt.time(15, 0))
    saturday_breakfast = models.TimeField(default=dt.time(7, 20))
    saturday_lunch = models.TimeField(default=dt.time(10, 0))
    saturday_dinner = models.TimeField(default=dt.time(15, 0))
    sunday_breakfast = models.TimeField(default=dt.time(7, 20))
    sunday_lunch = models.TimeField(default=dt.time(10, 0))
    sunday_dinner = models.TimeField(default=dt.time(15, 0))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Place(models.Model):
    name = models.CharField(max_length=50)
    department = models.ForeignKey(Department, models.CASCADE)
    postal_code = models.CharField(max_length=20)

    def __str__(self) -> str:
        return f"{self.department} | {self.name}"

    class Meta:
       ordering = ['department']


class Position(models.Model):
    name = models.CharField(max_length=100)
    area_fk = models.ForeignKey(Area, models.CASCADE, null=True, blank=True)


    def __str__(self) -> str:
        return f"{self.area_fk.name} | {self.name}"

    class Meta:
       ordering = ['area_fk']


class Schedule(models.Model):
    colaborator = models.ForeignKey(Colaborator, models.CASCADE)
    first_day_of_week = models.DateField()
    monday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_monday')
    tuesday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_tuesday')
    wednesday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_wednesday')
    thursday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_thursday')
    friday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_friday')
    saturday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_saturday', null=True, blank=True)
    sunday = models.ForeignKey('ScheduleDay', models.CASCADE, related_name='schedule_day_sunday', null=True, blank=True)


class ScheduleDay(models.Model):
    day = models.DateField()
    room = models.ForeignKey('ScheduleRoom', models.CASCADE)
    breakfast = models.BooleanField(default=False)
    breakfast_vegan = models.BooleanField(default=False)
    lunch = models.BooleanField(default=False)
    lunch_vegan = models.BooleanField(default=False)
    dinner = models.BooleanField(default=False)
    dinner_vegan = models.BooleanField(default=False)
    breakfast_confirmed = models.BooleanField(default=False)
    breakfast_vegan_confirmed = models.BooleanField(default=False)
    lunch_confirmed = models.BooleanField(default=False)
    lunch_vegan_confirmed = models.BooleanField(default=False)
    dinner_confirmed = models.BooleanField(default=False)
    dinner_vegan_confirmed = models.BooleanField(default=False)

    def __str__(self) -> str:
        b = "B" if self.breakfast else "Bv" if self.breakfast_vegan else ""
        l = "L" if self.lunch else "Lv" if self.lunch_vegan else ""
        d = "D" if self.dinner else "Dv" if self.dinner_vegan else ""
        bld = b + l + d
        return f"{self.day} || {self.room} || {bld}"


class ScheduleRoom(models.Model):
    name = models.CharField(max_length=100)
    picture = models.ImageField(upload_to='shedule_room')
    order = models.FloatField(default=0)
    capacity = models.IntegerField()
    available = models.BooleanField(default=True)
    
    ######
    #Organizar Excel
    place = models.ForeignKey(Place, models.CASCADE, null=True, blank=True)
    ######

    class Meta:
        ordering = ('order', )

    def __str__(self) -> str:
        return f"{self.name} | {self.capacity} puestos | {'habilitada' if self.available else 'deshabilitada'}"


class Task(models.Model):
    colaborator = models.OneToOneField(Colaborator, models.CASCADE)
    percentage = models.IntegerField(default=0)
    hours = models.IntegerField(default=43)
    last_update = models.DateTimeField(auto_now=True)
