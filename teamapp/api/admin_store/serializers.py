from api.utils import colaborator as utils_colabotator
from dashboard import models as dashboard_models
from datetime import datetime
from django.contrib.auth import models as auth_models
from django.db.models import Q
from store import models as store_models
from rest_framework import serializers



class Colaborator(serializers.ModelSerializer):
    class User(serializers.ModelSerializer):
        class Meta:
            model = auth_models.User
            fields = ['id', 'first_name', 'last_name', 'email']

    class Company(serializers.ModelSerializer):
        class Meta:
            model = dashboard_models.Company
            fields = '__all__'

    class Position(serializers.ModelSerializer):
        class Meta:
            model = dashboard_models.Position
            fields = '__all__'

    class Place(serializers.ModelSerializer):
        class Department(serializers.ModelSerializer):
            class Country(serializers.ModelSerializer):
                class Meta:
                    model = dashboard_models.Country
                    fields = '__all__'


            country = Country()

            class Meta: 
                model = dashboard_models.Department
                fields = '__all__'


        department = Department()

        class Meta:
            model = dashboard_models.Place
            fields = '__all__'

    class Schedule(serializers.ModelSerializer):
        class ScheduleDay(serializers.ModelSerializer):
            class ScheduleRoom(serializers.ModelSerializer):
                class Meta:
                    model = dashboard_models.ScheduleRoom
                    fields = '__all__'


            room = ScheduleRoom()

            class Meta:
                model = dashboard_models.ScheduleDay
                fields = '__all__'


        monday = ScheduleDay()
        tuesday = ScheduleDay()
        wednesday = ScheduleDay()
        thursday = ScheduleDay()
        friday = ScheduleDay()
        saturday = ScheduleDay()
        sunday = ScheduleDay()
        class Meta:
            model = dashboard_models.Schedule
            fields = '__all__'


    user = User()
    company = Company(many=True)
    position = Position(many=True)
    place = Place()

    class Meta:
        model = dashboard_models.Colaborator
        exclude = [
            'document_type',
            'document_number'
        ]


    def to_representation(self, instance):
        colaborator = super().to_representation(instance)

        today = datetime.now().date()
        day_query = Q(monday__day__gte=today) \
            | Q(tuesday__day__gte=today) \
            | Q(wednesday__day__gte=today) \
            | Q(thursday__day__gte=today) \
            | Q(friday__day__gte=today) \
            | Q(saturday__day__gte=today) \
            | Q(sunday__day__gte=today) 
        # Agregar horario del colaborador
        schedule = dashboard_models.Schedule.objects.filter(
            Q(colaborator=instance) & day_query
        ).order_by('first_day_of_week')
        
        if schedule.count() == 0:
            colaborator['schedule'] = {}
        elif schedule.count() >= 1:
            colaborator['schedule'] = self.Schedule(schedule[0]).data

        return colaborator


class ColaboratorSetPubliKey(serializers.ModelSerializer):
    class Meta:
        model = dashboard_models.Colaborator
        fields = ['public_key']

    def validate(self, attrs):
        # Validar que el colaborador no tenga una billetera asignada
        if self.instance.public_key and len(self.instance.public_key) == 42: # NOTE: 42 es la longitud de una llave pública
            raise serializers.ValidationError('El colaborador ya tiene una billetera asignada')

        # NOTE: Validatate unique public_key
        public_key = attrs.get('public_key')
        colaborator_query = dashboard_models.Colaborator.objects.filter(
            public_key=public_key
        )
        if colaborator_query.exists():
            raise serializers.ValidationError('La llave pública ya está en uso')
        
        return attrs
    
    def save(self):
        self.instance.public_key = self.validated_data.get('public_key')
        self.instance.save()

        # Verificar si el colaborador tiene registro de Balance
        balance_obj = store_models.Balance.objects.filter(
            colaborator=self.instance
        ).first()
        if not balance_obj:
            store_models.Balance.objects.create(
                colaborator=self.instance
            )

        return self.instance



class UWattEvent(serializers.Serializer):
    id = serializers.IntegerField()

    def validate(self, attrs):
        # Buscar UWattEvent
        self.uwatt_event_obj = store_models.UWattEvent.objects.filter(
            id=attrs.get('id'),
            proccessed=False
        ).first()

        if not self.uwatt_event_obj:
            raise serializers.ValidationError('UWattEvent no encontrado')
        
        return attrs
    
    def save(self):
        uwatt_event_obj = utils_colabotator.uwatt_event_processing(self.uwatt_event_obj)
        return uwatt_event_obj
