""" Leer un documento Excel con horarios de la oficina
"""

def find_room(rooms: list, day: list, full_name: str):
    """Buscar colaborador en la lista del día y retornar el nombre de la sala"""
    room_name = [rooms[i] for i, v in enumerate(day) if v and v.strip(" ").strip(".") == full_name]
    return room_name[0] if room_name else None


def schedule_per_colaborator(column: list, worksheet: list, colaborator_query: list, date_week: list, rooms: list):
    col0_top, col0_bottom = f'{column[0]}3', f'{column[0]}24'
    col1_top, col1_bottom = f'{column[1]}3', f'{column[1]}24'
    col2_top, col2_bottom = f'{column[2]}3', f'{column[2]}24'
    col3_top, col3_bottom = f'{column[3]}3', f'{column[3]}24'
    col4_top, col4_bottom = f'{column[4]}3', f'{column[4]}24'
    col5_top, col5_bottom = f'{column[5]}3', f'{column[5]}24'

    monday = [r[0].value for r in worksheet[col0_top:col0_bottom]]
    tuesday = [r[0].value for r in worksheet[col1_top:col1_bottom]]
    wednesday = [r[0].value for r in worksheet[col2_top:col2_bottom]]
    thursday = [r[0].value for r in worksheet[col3_top:col3_bottom]]
    friday = [r[0].value for r in worksheet[col4_top:col4_bottom]]
    saturday = [r[0].value for r in worksheet[col5_top:col5_bottom]]

    schedule_list = []

    for colaborator in colaborator_query:
        full_name = colaborator.user.get_full_name()

        try:
        
            # Buscar el nombre de la sala o colocar por defecto 'Virtual'
            # Monday
            room_name = find_room(rooms, monday, full_name) or 'Virtual'
            schedule_room = models.ScheduleRoom.objects.get(name=room_name)
            schedule_day_monday = models.ScheduleDay.objects.create(
                day=date_week[0],
                room=schedule_room
            )
            # Tuesday
            room_name = find_room(rooms, tuesday, full_name) or 'Virtual'
            schedule_room = models.ScheduleRoom.objects.get(name=room_name)
            schedule_day_tuesday = models.ScheduleDay.objects.create(
                day=date_week[1],
                room=schedule_room
            )
            # Wednesday
            room_name = find_room(rooms, wednesday, full_name) or 'Virtual'
            schedule_room = models.ScheduleRoom.objects.get(name=room_name)
            schedule_day_wednesday = models.ScheduleDay.objects.create(
                day=date_week[2],
                room=schedule_room
            )
            # Thursday
            room_name = find_room(rooms, thursday, full_name) or 'Virtual'
            schedule_room = models.ScheduleRoom.objects.get(name=room_name)
            schedule_day_thursday = models.ScheduleDay.objects.create(
                day=date_week[3],
                room=schedule_room
            )
            # Friday
            room_name = find_room(rooms, friday, full_name) or 'Virtual'
            schedule_room = models.ScheduleRoom.objects.get(name=room_name)
            schedule_day_friday = models.ScheduleDay.objects.create(
                day=date_week[4],
                room=schedule_room
            )
            # Saturday
            room_name = find_room(rooms, saturday, full_name) or 'Virtual'
            schedule_room = models.ScheduleRoom.objects.get(name=room_name)
            schedule_day_saturday = models.ScheduleDay.objects.create(
                day=date_week[5],
                room=schedule_room
            )
            schedule_list.append(
                models.Schedule.objects.create(
                    colaborator=colaborator,
                    first_day_of_week=date_week[0],
                    monday=schedule_day_monday,
                    tuesday=schedule_day_tuesday,
                    wednesday=schedule_day_wednesday,
                    thursday=schedule_day_thursday,
                    friday=schedule_day_friday,
                    saturday=schedule_day_saturday
                )
            )
        except models.ScheduleRoom.DoesNotExist as m:
            print(m)

    return schedule_list


if __name__ == '__main__':
    import openpyxl
    from dashboard import models
    from datetime import timedelta
    from django.utils import timezone

    # Lectura de archivo
    wb = openpyxl.open('../data/horario1.xlsx', 'r')
    worksheet = wb['Sheet1']

    # Estructura de los horarios en la hoja
    rooms = ['Quoia']*3
    rooms += ['Unergy']*4
    rooms += ['Zentrack']*4
    rooms += ['Solenium']*4
    rooms += ['Sala']*2
    rooms += ['Hamaca']
    rooms += ['AI']*2
    rooms += ['Balcón']*2

    # Schedule 1
    schedule1_column = ['B', 'C', 'D', 'E', 'F', 'G']
    schedule1_first_day_of_week = worksheet['A1'].value
    schedule1_first_day_of_week = timezone.localtime(schedule1_first_day_of_week.astimezone())
    schedule1_first_day_of_week = schedule1_first_day_of_week.date()
    # Armar una lista de fechas desde el primer día de la semana (first_day_of_week)
    schedule1_date_week = [schedule1_first_day_of_week]
    schedule1_date_week += [schedule1_first_day_of_week + timedelta(days=days) for days in range(1, 6)]

    # Schedule 2
    schedule2_column = ['J', 'K', 'L', 'M', 'N', 'O']
    schedule2_first_day_of_week = worksheet['I1'].value
    schedule2_first_day_of_week = timezone.localtime(schedule2_first_day_of_week.astimezone())
    schedule2_first_day_of_week = schedule2_first_day_of_week.date()
    # Armar una lista de fechas desde el primer día de la semana (first_day_of_week)
    schedule2_date_week = [schedule2_first_day_of_week]
    schedule2_date_week += [schedule2_first_day_of_week + timedelta(days=days) for days in range(1, 6)]

    # Schedule 3
    schedule3_column = ['R', 'S', 'T', 'U', 'V', 'W']
    schedule3_first_day_of_week = worksheet['Q1'].value
    schedule3_first_day_of_week = timezone.localtime(schedule3_first_day_of_week.astimezone())
    schedule3_first_day_of_week = schedule3_first_day_of_week.date()
    # Armar una lista de fechas desde el primer día de la semana (first_day_of_week)
    schedule3_date_week = [schedule3_first_day_of_week]
    schedule3_date_week += [schedule3_first_day_of_week + timedelta(days=days) for days in range(1, 6)]

    # Schedule 4
    schedule4_column = ['Z', 'AA', 'AB', 'AC', 'AD', 'AE']
    schedule4_first_day_of_week = worksheet['Y1'].value
    schedule4_first_day_of_week = timezone.localtime(schedule4_first_day_of_week.astimezone())
    schedule4_first_day_of_week = schedule4_first_day_of_week.date()
    # Armar una lista de fechas desde el primer día de la semana (first_day_of_week)
    schedule4_date_week = [schedule4_first_day_of_week]
    schedule4_date_week += [schedule4_first_day_of_week + timedelta(days=days) for days in range(1, 6)]

    # Lista de colaboradores
    # colaborator_query = ['Felipe', 'Alejandro R']
    colaborator_query = models.Colaborator.objects.all()

    schedule1 = schedule_per_colaborator(schedule1_column, worksheet, colaborator_query, schedule1_date_week, rooms)
    schedule2 = schedule_per_colaborator(schedule2_column, worksheet, colaborator_query, schedule2_date_week, rooms)
    schedule3 = schedule_per_colaborator(schedule3_column, worksheet, colaborator_query, schedule3_date_week, rooms)
    schedule4 = schedule_per_colaborator(schedule4_column, worksheet, colaborator_query, schedule4_date_week, rooms)
    print("Documento cargado!")