import random
from dashboard import models
from rest_framework import serializers


class Colaborator(serializers.ModelSerializer):
    class Meta:
        model = models.Colaborator
        fields = '__all__'


    def to_representation(self, instance):
        """
        Default object
        {
            'user_id': 1,
            'day_to_office': ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'],
            'team': 'unergy',
            'room': ['s1', 's2', 's3', 's4', 's5', 's6', 's7']
        }
        """
        day_to_office = [
            'Lunes' if instance.monday else '',
            'Martes' if instance.tuesday else '',
            'Miércoles' if instance.wednesday else '',
            'Jueves' if instance.thursday else '',
            'Viernes' if instance.friday else '',
            'Sábado' if instance.saturday else '',
            'Domingo' if instance.sunday else '',
        ]
        day_to_office = list(filter(lambda day: day, day_to_office))

        # Buscar las salas en las que sí puede estar
        schedule_room_rep_yes = instance.rooms.all()
        room = list(schedule_room_rep_yes.values_list('name', flat=True))

        context = {
            'user_id': instance.pk,
            'user_name': instance.user.get_full_name(),
            'day_to_office': day_to_office,
            'company': instance.company.pk if instance.company else -1,
            'room': room
        }

        return context


# Buscar los colaboradores que pueden venir hoy
def fill_rooms(colaborators_today: list, shcedule_room_rep: dict):

    # Ubicarlos en una sala aleatoriamente dependiendo de las salas habilitadas para cada colaborador
    colaborator_assigned_list_id = []

    for room in shcedule_room_rep:
        len_colaborators_today = len(colaborators_today) - 1

        if len_colaborators_today > 0:
            # Tomar aleatoriamente el indice de un colaborador de la lista faltante de colaboradores
            random_index = round(round(random.random(), 2) * 100)
            if random_index > len_colaborators_today:
                random_index = random_index % len_colaborators_today

            colaborator = colaborators_today[random_index]
            del colaborators_today[random_index]

            # Validar que el user_id del colaborador no se haya incluido en ninguna de las salas
            if colaborator['user_id'] not in colaborator_assigned_list_id:
                # Validar que el colaborador pueda ocupar la sala 'room'
                if room['name'] in colaborator['room']:
                    room['list'].append(colaborator)
                    colaborator_assigned_list_id.append(colaborator['user_id'])


            # Llenar la sala 'room' con el colaborador si cumple la restriccion de poder estar en la sala
            # y si la sala aun no se ha llenado
            while len(colaborators_today) > 1 and len(room['list']) < room['capacity']:
                len_colaborators_today = len(colaborators_today) - 1
                
                if len_colaborators_today > 0:
                    # Tomar aleatoriamente el indice de un colaborador de la lista faltante de colaboradores
                    random_index = round(round(random.random(), 2) * 100)
                    if random_index > len_colaborators_today:
                        random_index = random_index % len_colaborators_today
                
                    colaborator = colaborators_today[random_index]
                    del colaborators_today[random_index]

                    # Validar que el user_id del colaborador no se haya incluido en ninguna de las salas
                    if colaborator['user_id'] not in colaborator_assigned_list_id:
                        # Validar que el colaborador pueda ocupar la sala 'room'
                        if room['name'] in colaborator['room']:
                            room['list'].append(colaborator)
                            colaborator_assigned_list_id.append(colaborator['user_id'])
                


    return shcedule_room_rep


colaborator_query = models.Colaborator.objects.all()
colaborator_rep = Colaborator(colaborator_query, many=True).data

DAYS = [
    'Lunes',
    'Martes',
    'Miércoles',
    'Jueves',
    'Viernes',
    'Sábado',
    'Domingo',
]

schedule_room_query = models.ScheduleRoom.objects.filter(
    available=True
).exclude(
    name='Virtual'
).values('name', 'capacity')

for today in DAYS:
    shcedule_room_rep = list(map(lambda room_l: {**room_l, 'list': []}, schedule_room_query ))
    colaborators_today = list(filter(lambda colaborator: today in colaborator['day_to_office'], colaborator_rep))
    colaborators_per_room = fill_rooms(colaborators_today[:], shcedule_room_rep[:])
    
    for room in colaborators_per_room:
        colaborators_list_pk = [(c['user_id'], c['user_name']) for c in room['list']]
        
        print(f'[{today}][{room["name"]}]: {colaborators_list_pk}')

    print("-"*50)

