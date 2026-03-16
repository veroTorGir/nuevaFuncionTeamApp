from dashboard import models
from rest_framework import serializers
from dashboard import models as dashboard_models


class Colaborator(serializers.ModelSerializer):
    class Position(serializers.ModelSerializer):
        class Meta:
            model = models.Position
            fields = '__all__'

    class Company(serializers.ModelSerializer):
        class Meta:
            model = models.Company
            fields = ['pk']


    position = Position(many=True)
    company = Company(many=True)
    
    class Meta:
        model = models.Colaborator
        fields = '__all__'


    def to_representation(self, instance):
        """
        Default object
        {
            'user_id': 1,
            'user_name': 'Colaborator Uno',
            'number_of_days': 7,
            'day_to_office': ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'],
            'company': [
                {
                    'id': 1
                }
            ],
            'rooms': ['s1', 's2', 's3', 's4', 's5', 's6', 's7'],
            'position': [
                {
                    'id': 1,
                    'name': '',
                    'area_fk': 1 
                }
            ]
        }
        """
        days_map = [
            ('Lunes', instance.monday),
            ('Martes', instance.tuesday),
            ('Miércoles', instance.wednesday),
            ('Jueves', instance.thursday),
            ('Viernes', instance.friday),
            ('Sábado', instance.saturday),
            ('Domingo', instance.sunday),
        ]
        day_to_office = [day for day, present in days_map if present]
        
        # Buscar las salas en las que sí puede estar
        schedule_room_rep_yes = instance.rooms.all()
        rooms = list(schedule_room_rep_yes.values_list('name', flat=True))

        context = {
            'user_id': instance.pk,
            'user_name': instance.user.get_full_name(),
            'number_of_days': instance.number_of_days,
            'day_to_office': day_to_office,
            'company': self.Company(instance.company, many=True).data,
            'rooms': rooms,
            'position': self.Position(instance.position, many=True).data,
            'priorized': instance.priorized,
        }

        return context


class ScheduleRoom(serializers.ModelSerializer):
    class Meta:
        model = models.ScheduleRoom
        fields = [
            'id',
            'name',
            'capacity'
        ]
    
    def to_representation(self, instance):
        """Default object
        {
            'id': 1,
            'name': 's1',
            'capacity': 10,
            'colaborators': []
        }
        """
        schedule_room_rep = super().to_representation(instance)
        schedule_room_rep['colaborators'] = []
        return schedule_room_rep


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = dashboard_models.Company
        fields = ['id', 'name', 'logo']
        read_only_fields = fields


class PlaceSerializer(serializers.ModelSerializer):
    class Department(serializers.ModelSerializer):
        class Country(serializers.ModelSerializer):
            class Meta:
                model = dashboard_models.Country
                fields = ['id', 'name']

        country = Country()

        class Meta:
            model = dashboard_models.Department
            fields = ['id', 'name', 'postal_code', 'country']

    department = Department()

    class Meta:
        model = dashboard_models.Place
        fields = ['id', 'name', 'department']
        read_only_fields = fields

# Pruebas
# schedule_room_rep_week = make()
# df = get_df(schedule_room_rep_week)
# df.to_excel('test1.xlsx', sheet_name='sheet1', index=False)