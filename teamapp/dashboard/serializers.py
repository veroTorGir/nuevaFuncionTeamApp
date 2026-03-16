from asgiref.sync import AsyncToSync
from channels.layers import get_channel_layer
from datetime import datetime
from django.contrib import auth
from django.db.models import Q
from rest_framework import serializers
from store import models as store_models
from . import models, utils


class Area(serializers.ModelSerializer):
    class Meta:
        model = models.Area
        fields = '__all__'


class Door(serializers.ModelSerializer):
    class Company(serializers.ModelSerializer):
        class Meta:
            model = models.Company
            fields = '__all__'
    
    company = Company()
    
    class Meta:
        model = models.Door
        fields = ['id', 'name', 'picture', 'company']



class ScheduleDay(serializers.ModelSerializer):
    class ScheduleRoom(serializers.ModelSerializer):
        class Meta:
            model = models.ScheduleRoom
            fields = '__all__'


    room = ScheduleRoom()

    class Meta:
        model = models.ScheduleDay
        fields = '__all__'


class Schedule(serializers.ModelSerializer):
    monday = ScheduleDay()
    tuesday = ScheduleDay()
    wednesday = ScheduleDay()
    thursday = ScheduleDay()
    friday = ScheduleDay()
    saturday = ScheduleDay()
    sunday = ScheduleDay()
    class Meta:
        model = models.Schedule
        fields = '__all__'


class ScheduleUploadExcel(serializers.Serializer):
    document = serializers.FileField()

    def to_representation(self, instance):
        document = instance['document']
        # Lista de colaboradores
        # colaborator_query = ['Felipe', 'Alejandro R']
        colaborator_query = models.Colaborator.objects.filter(
            user__is_active=True
        )
        schedule__query = utils.schedule_structure(colaborator_query, document)
        if schedule__query:
            context = {
                'default_message': ['schedule created successfully']
            }

        else:
            context = {
                'default_message': ['there was a problem creating the schedule']
            }

        return context


class ScheduleToday(serializers.Serializer):
    room_name = serializers.CharField()
    room_capacity = serializers.IntegerField()
    room_occupied = serializers.IntegerField()


class ScheduleRoom(serializers.ModelSerializer):
    class Meta:
        model = models.ScheduleRoom
        fields = '__all__'


class ScheduleGeneratePreview(serializers.Serializer):
    spread_sheet_url_shared = serializers.URLField()


class Colaborator(serializers.ModelSerializer):
    class User(serializers.ModelSerializer):
        class Meta:
            model = auth.models.User
            fields = ['id', 'first_name', 'last_name', 'email']

    class Company(serializers.ModelSerializer):
        class Meta:
            model = models.Company
            fields = '__all__'

    class Position(serializers.ModelSerializer):
        class Meta:
            model = models.Position
            fields = '__all__'

    class Place(serializers.ModelSerializer):
        class Department(serializers.ModelSerializer):
            class Country(serializers.ModelSerializer):
                class Meta:
                    model = models.Country
                    fields = '__all__'


            country = Country()

            class Meta: 
                model = models.Department
                fields = '__all__'


        department = Department()

        class Meta:
            model = models.Place
            fields = '__all__'


    user = User()
    company = Company(many=True)
    position = Position(many=True)
    place = Place()

    class Meta:
        model = models.Colaborator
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
        schedule = models.Schedule.objects.filter(
            Q(colaborator=instance) & day_query
        ).order_by('first_day_of_week')
        
        if schedule.count() == 0:
            colaborator['schedule'] = {}
        elif schedule.count() >= 1:
            colaborator['schedule'] = Schedule(schedule[0]).data

        return colaborator


class ColaboratorRechargue(serializers.Serializer):
    value = serializers.FloatField()


class ColaboratorScheduleUploadExcel(serializers.Serializer):
    document = serializers.FileField(required=False)

    def to_representation(self, instance):
        colaborator_obj = self.context['colaborator_obj']
        
        document = instance.get('document') or utils.create_schedule_document_mock(colaborator_obj)
        
        # TODO: Mientras se hace que utils.schedule_structure permita un solo objeto y no solo una lista
        colaborator_query = [colaborator_obj]
        schedule__query = utils.schedule_structure(colaborator_query, document)
        
        if schedule__query:
            context = {
                'default_message': ['schedule created successfully']
            }

        else:
            context = {
                'default_message': ['there was a problem creating the schedule']
            }

        return context


class ColaboratorScheduleDay(serializers.ModelSerializer):
    class Meta:
        model = models.ScheduleDay
        fields = '__all__'
        read_only_fields = [
            'day',
            'room',
        ]


    @staticmethod
    def pubish_to_colaborators(schedule_day_rep):
        context = {
            'initial': False,
            'message_type': '100',
            'data': schedule_day_rep,
            'error': {}
        }

        channel_layer = get_channel_layer()
        AsyncToSync(channel_layer.group_send)(
            "restarurant_gl", 
            {
                "type": "broadcast_message",
                "context": context,
            }
        )
    

    def to_representation(self, instance):
        schedule_day_rep = super().to_representation(instance)
        return schedule_day_rep


class Balance(serializers.ModelSerializer):
    class Meta:
        model = store_models.Balance
        fields = '__all__'


class FoodRequestLimit(serializers.ModelSerializer):
    class Meta:
        model = models.FoodRequestLimit
        exclude = ['colaborator', 'created_at', 'updated_at']


class Task(serializers.ModelSerializer):
    # colaborator = Colaborator()
    class Meta:
        model = models.Task
        fields = '__all__'