import openpyxl
import pandas as pd
import pytz
import requests
import time
from api.utils import time_management
from dashboard import models
from datetime import datetime,timedelta
from django.conf import settings
from django.db.models import QuerySet
from django.utils import timezone
from store import models as store_models


CHECKLIST_FINISHED_NAME = '__Terminadas__(No tocar, solo Nicobot)'
HISTORICS_BOARD = ''
CARD_HOURS_DEFAULT_VALUE = 4.0
TAREAS_ADICIONALES_TARJETA_NOMBRE = 'Tareas adicionales'
SEPARADOR_PROXIMA_SEMANA_NOMBRE = '-- Próxima semana --'
HORAS_BASE = 43



def obtener_tablero_por_nombre(client, name):
    all_boards = client.list_boards()
    for b in all_boards:
        if b.name == name:
            return b


def progreso_tarjeta(nombre, progreso, horas_totales):
    WIDTH = 20
    progreso_on = int(WIDTH * progreso)
    progreso_off = WIDTH - progreso_on
    return f'{"█"*progreso_on}{"░"*progreso_off} {nombre}: {100*progreso:.0f}% de {horas_totales:.0f} horas planeadas'


def avance_tarjeta(tarjeta):

    # A veces tarjeta.fetch_custom_fields() saca un ConnectionError. Lo siguiente es para
    # insistir hasta poder tener la información de la tarjeta antes de continuar.
    tarjeta_actualizada = False
    while not tarjeta_actualizada:
        try:
            horas_cf = [cf for cf in tarjeta.fetch_custom_fields() if cf.name == 'Horas']
            tarjeta_actualizada = True
        except requests.exceptions.ConnectionError:
            print(f'Error de conexión obteniendo campos personalizados de tarjeta "{tarjeta.name}". Reintentando en 1 segundo...')
            time.sleep(1)
    
    if horas_cf:
        horas = horas_cf[0]
        full_card_score = horas.value
    else:
        full_card_score = CARD_HOURS_DEFAULT_VALUE

    # Si tiene checklist, porcentaje de checks completados:

    checklists_fetched = False

    while not checklists_fetched:
        try:
            checklists = tarjeta.fetch_checklists()
            checklists_fetched = True
        except requests.exceptions.ConnectionError:
            print(f'Error de conexión obteniendo campos personalizados de tarjeta "{tarjeta.name}". Reintentando en 1 segundo...')
            time.sleep(1)

    if checklists and len(tarjeta.checked) > 0:
        checklist_completados = 0
        checklist_totales = 0
        items_completados = []
        for checklist in tarjeta.checklists:
            if checklist.name != CHECKLIST_FINISHED_NAME:
                checklist_totales += len(checklist.items)
                items_completados_checklist = [c['name'] for c in checklist.items if c['checked']]
                checklist_completados += len(items_completados_checklist)
                items_completados.extend(items_completados_checklist)
        try:
            return checklist_completados / checklist_totales * full_card_score, full_card_score, items_completados
        except ZeroDivisionError:
            return 0, full_card_score, []

    # Si está marcada como completa en calendario:
    elif tarjeta.due_date != '' and tarjeta.is_due_complete:
        return 1.0 * full_card_score, full_card_score, []

    else:
        return 0, full_card_score, []


def reporte_progreso(tablero, user=None):

    tz_utc = pytz.timezone('UTC')        
    ahora = tz_utc.localize(datetime.utcnow()).astimezone(pytz.timezone('America/Bogota'))
    ahora = datetime.strftime(ahora, '%Y/%m/%d %H:%M')
    listas = tablero.all_lists()

    personas_progreso = {}
    horas_planeadas_ejecutadas_todos = 0
    horas_planeadas_totales_todos = 0
    horas_adicionales_ejecutadas_todos = 0
    horas_adicionales_totales_todos = 0
    
    str_payload = f"¡Así va el progreso de las metas de la semana! ({ahora})\n\n"

    for l in listas:

        if l.closed or l.name == '__Tareas completadas__': continue
        # if l.name != 'Nicolás V. - nvillegase': continue

        nombre_persona = l.name.split(" - ")[0]
        nombre_usuario = l.name.split(" - ")[1]
        if user == nombre_usuario:
            horas_planeadas_ejecutadas = 0
            horas_planeadas = 0
            horas_adicionales_ejecutadas = 0
            horas_adicionales = 0
            numero_tareas_adicionales = 0
            progreso = 0
            print(f'{nombre_persona}:')

            if l.cardsCnt():
                tarjetas = l.list_cards()
                for t in tarjetas:
                    if t.name == SEPARADOR_PROXIMA_SEMANA_NOMBRE: break
                    avance, total, items_completados = avance_tarjeta(t)
                    
                    if t.name == TAREAS_ADICIONALES_TARJETA_NOMBRE:
                        horas_adicionales_ejecutadas = avance
                        horas_adicionales = total
                        numero_tareas_adicionales = len(items_completados)
                    else:
                        horas_planeadas_ejecutadas += avance
                        horas_planeadas += total

                    print('\tTarjeta: ', t.name)
                    print(f'\t\tAvance: {avance}/{total} horas')

                horas_planeadas_ejecutadas_todos += horas_planeadas_ejecutadas
                horas_planeadas_totales_todos += horas_planeadas
                horas_adicionales_ejecutadas_todos += horas_adicionales_ejecutadas
                horas_adicionales_totales_todos += horas_adicionales

                try:
                    progreso = ((horas_planeadas_ejecutadas + horas_adicionales_ejecutadas) / 
                                (horas_planeadas + horas_adicionales))
                except ZeroDivisionError:
                    progreso = 0

                print(f'\tProgreso semana: {100 * progreso:.0f}%\n---------\n')

            str_reporte_persona = progreso_tarjeta(nombre_persona, progreso, (horas_planeadas + horas_adicionales))
            str_payload += str_reporte_persona + '\n'

            personas_progreso[nombre_usuario] = {
                'progreso' : progreso,
                'nombre': nombre_persona,
                'nombre_usuario': nombre_usuario,
                'horas_planeadas_ejecutadas': horas_planeadas_ejecutadas,
                'horas_adicionales_ejecutadas': horas_adicionales_ejecutadas,
                'horas_planeadas': horas_planeadas,
                'horas_adicionales': horas_adicionales,
                'horas_base': HORAS_BASE,
                'numero_tareas_adicionales': numero_tareas_adicionales,
                'str' : str_reporte_persona,
            }
        
    progreso_equipo = ((horas_planeadas_ejecutadas_todos + horas_adicionales_ejecutadas_todos) / 
                        (horas_planeadas_totales_todos + horas_adicionales_totales_todos))

    str_reporte_equipo = progreso_tarjeta(
        '__Progreso General Equipo__', 
        progreso_equipo, 
        (horas_planeadas_totales_todos + horas_adicionales_totales_todos)
    )
    str_payload += str_reporte_equipo

    personas_progreso['__Progreso General Equipo__'] = {
        'progreso' : progreso_equipo,
        'nombre': nombre_persona,
        'horas_planeadas_ejecutadas': horas_planeadas_ejecutadas,
        'horas_adicionales_ejecutadas': horas_adicionales_ejecutadas,
        'horas_planeadas': horas_planeadas,
        'horas_adicionales': horas_adicionales,
        'str' : str_reporte_equipo,
    }

    print(str_payload)

    return personas_progreso


# Discord

def discord_notification_balance(balance_obj: store_models.Balance):
    url_webhook = settings.CONFIG_DISCORD['webhook']['tiendita']

    discord_tag = f"<@{balance_obj.colaborator.discord_id}>" or balance_obj.colaborator.user.get_full_name()

    requests.post(
        url_webhook,
        {
            'content': f'{discord_tag} ahora tiene ${balance_obj.value/100:,.2f}'
        }
    )


def download_and_set_profile_picture(colaborator_obj, url_picture: str):
    try:
        response = requests.get(url_picture)
        if response.status_code == 200:
            from django.core.files.base import ContentFile
            file_name = f'profile_picture_{colaborator_obj.user.username}.png'
            colaborator_obj.profile_picture.save(
                file_name,
                ContentFile(response.content),
                save=True
            )
    except Exception as e:
        print(f"Error downloading profile picture for {colaborator_obj.user.username}: {e}")

# Schedule

def create_schedule_document_mock(colaborator_obj):
    # Get the first day of the week
    today = timezone.now()
    first_day_of_week = time_management.get_first_day_of_week(today)
    first_day_of_week_date = first_day_of_week.date()

    # Create a excel document
    document = openpyxl.Workbook()
    worksheet = document.active
    worksheet.title = 'Sheet1'

    # Add on A1, I1, Q1, Y1 the first date of weekend
    worksheet.cell(row=1, column=1).value = first_day_of_week_date

    schedule2_cellname_of_date = "I1"
    worksheet.cell(row=1, column=9).value = first_day_of_week_date + timedelta(days=7)

    schedule3_cellname_of_date = "Q1"
    worksheet.cell(row=1, column=17).value = first_day_of_week_date + timedelta(days=14)

    schedule4_cellname_of_date = "Y1"
    worksheet.cell(row=1, column=25).value = first_day_of_week_date + timedelta(days=21)

    # Add on the Second Row the name of days
    # Lunes, Martes, Miércoles, Jueves, Viernes, Sábado, Domingo
    days = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

    for fdow in [1, 9, 17, 25]:
        for i, day in enumerate(days):
            worksheet.cell(row=2, column=fdow + i).value = day

    # Save document
    dir_path = settings.MEDIA_ROOT / 'schedules'
    dir_path.mkdir(parents=True, exist_ok=True)
    document_path = dir_path / f"schedule_{colaborator_obj.user.username}_{first_day_of_week_date}.xlsx"
    document.save(document_path)

    return document_path


def get_room_for_collaborator(rooms: list, day: list, full_name: str):
    """Buscar colaborador en la lista del día y retornar el nombre de la sala"""
    room_name = [rooms[i] for i, v in enumerate(day) if v and v.strip(" ").strip(".") == full_name]

    if room_name:
        schedule_room_obj = models.ScheduleRoom.objects.get(name=room_name[0])
    else: # ScheduleRoom: name = 'Virtual'
        schedule_room_obj = models.ScheduleRoom.objects.get(name='Virtual')

    return schedule_room_obj


def schedule_per_colaborator(column: list, document, cellname_of_date: str, colaborator_query: QuerySet[models.Colaborator]):
    """Crear un horario para cada colaborador en la hoja de excel
    y retornar una lista de los horarios creados

    Args:
        column (list): Lista de columnas de la hoja de excel
        document (str): Documento de excel a leer
        cellname_of_date (str): Celda de la fecha desde la que inicia la semana
        colaborator_query (list): Lista de colaboradores a los que se les va a crear el horario
    """
    # 1. Lectura de archivo
    wb = openpyxl.load_workbook(document)
    worksheet = wb['Sheet1']

    # 2. Obtener la fecha de la celda determinada
    first_day_of_week = worksheet[cellname_of_date].value
    first_day_of_week = timezone.localtime(first_day_of_week.astimezone())
    first_day_of_week = first_day_of_week.date()

    # 3. Estructura de los horarios según la base de datos
    schedule_room_query = models.ScheduleRoom.objects.exclude(
        name='Virtual'
    ).exclude(
        available=False
    ).order_by('order')

    # 3.1. Crear una lista de salas con su capacidad
    # ej.
    #       name: 'Sala 1', capacity: 4
    #       name: 'Sala 2', capacity: 2
    #       name: 'Sala 3', capacity: 3
    #
    # rooms = ['Sala 1', 'Sala 1', 'Sala 1', 'Sala 1', 'Sala 2', 'Sala 2', 'Sala 3', 'Sala 3', 'Sala 3']

    rooms = []
    for schedule_room_obj in schedule_room_query:
        rooms += [schedule_room_obj.name] * schedule_room_obj.capacity

    # 4. Armar rangos de cada columna a partir de la fila 3
    row_top = 3
    row_bottom = row_top + len(rooms)
    
    schedule_list = []

    for colaborator in colaborator_query:
        full_name = colaborator.user.get_full_name()

        try:
            # Obtener o crear un Schedule para cada colaborador
            schedule_obj = models.Schedule.objects.get(
                colaborator=colaborator,
                first_day_of_week=first_day_of_week
            )
        except models.Schedule.DoesNotExist:
            schedule_obj = None

        try:
            # Sala por defecto
            schedule_day_list = []

            # Iterar sobre una lista de dias para encontrar la sala
            # y poder crear todos los 7 días (lunes-domingo) para cada usuario
            for day_i in range(0, 7):
                # Obtener la lista de colaboradores del día i
                col_row_top = f'{column[day_i]}{row_top}'
                col_row_bottom = f'{column[day_i]}{row_bottom}'
                
                column_of_day_i = worksheet[col_row_top:col_row_bottom]
                colaborators_of_day_i = [row[0].value for row in column_of_day_i]

                # Buscar el nombre de la sala o colocar por defecto 'Virtual'
                schedule_room_obj = get_room_for_collaborator(rooms, colaborators_of_day_i, full_name)

                # Calcular la fecha del día i
                if day_i == 0:
                    # Lunes
                    day_tmp = first_day_of_week
                else:
                    # Martes, Miercoles, Jueves, Viernes, Sabado
                    day_tmp = first_day_of_week + timedelta(days=day_i)
            
                # Optimizacion para que no se cree un ScheduleDay siempre porque van a quedar algunos sin relacionar y llenar la db
                if schedule_obj:
                    # Obtener un ScheduleDay por día
                    if day_i == 0:
                        schedule_day_obj = schedule_obj.monday
                    elif day_i == 1:
                        schedule_day_obj = schedule_obj.tuesday
                    elif day_i == 2:
                        schedule_day_obj = schedule_obj.wednesday
                    elif day_i == 3:
                        schedule_day_obj = schedule_obj.thursday
                    elif day_i == 4:
                        schedule_day_obj = schedule_obj.friday
                    elif day_i == 5:
                        schedule_day_obj = schedule_obj.saturday
                    elif day_i == 6:
                        schedule_day_obj = schedule_obj.sunday
                    else:
                        # NOTE: No se crea un ScheduleDay para un día que no existe
                        continue
                else:
                    schedule_day_obj = None
                
                # Editar o crear el ScheduleDay
                if schedule_day_obj:
                    schedule_day_obj.room = schedule_room_obj
                    schedule_day_obj.save()
                else:
                    schedule_day_obj = models.ScheduleDay.objects.create(
                        day=day_tmp,
                        room=schedule_room_obj
                    )

                schedule_day_list.append(schedule_day_obj)

            # Actualizar el Schedule con los ScheduleDay
            if schedule_obj:
                schedule_obj.monday = schedule_day_list[0]
                schedule_obj.tuesday = schedule_day_list[1]
                schedule_obj.wednesday = schedule_day_list[2]
                schedule_obj.thursday = schedule_day_list[3]
                schedule_obj.friday = schedule_day_list[4]
                schedule_obj.saturday = schedule_day_list[5]
                schedule_obj.sunday = schedule_day_list[6]
                schedule_obj.save()
            else:
                schedule_obj = models.Schedule.objects.create(
                    colaborator=colaborator,
                    first_day_of_week=first_day_of_week,
                    monday=schedule_day_list[0],
                    tuesday=schedule_day_list[1],
                    wednesday=schedule_day_list[2],
                    thursday=schedule_day_list[3],
                    friday=schedule_day_list[4],
                    saturday=schedule_day_list[5],
                    sunday=schedule_day_list[6]
                )
            
            schedule_list.append(schedule_obj)

        except models.ScheduleRoom.DoesNotExist as m:
            print(m)

    return schedule_list


def schedule_structure(colaborator_query: QuerySet[models.Colaborator], document):

    # Schedule 1
    schedule1_cellname_of_date = 'A1'
    schedule1_column = ['B', 'C', 'D', 'E', 'F', 'G', 'H']

    # Schedule 2
    schedule2_cellname_of_date = 'I1'
    schedule2_column = ['J', 'K', 'L', 'M', 'N', 'O', 'P']

    # Schedule 3
    schedule3_cellname_of_date = 'Q1'
    schedule3_column = ['R', 'S', 'T', 'U', 'V', 'W', 'X']

    # Schedule 4
    schedule4_cellname_of_date = 'Y1'
    schedule4_column = ['Z', 'AA', 'AB', 'AC', 'AD', 'AE', 'AF']

    schedule1 = schedule_per_colaborator(schedule1_column, document, schedule1_cellname_of_date, colaborator_query)
    schedule2 = schedule_per_colaborator(schedule2_column, document, schedule2_cellname_of_date, colaborator_query)
    schedule3 = schedule_per_colaborator(schedule3_column, document, schedule3_cellname_of_date, colaborator_query)
    schedule4 = schedule_per_colaborator(schedule4_column, document, schedule4_cellname_of_date, colaborator_query)
    return schedule1 + schedule2 + schedule3 + schedule4


def get_schedule_day(colaborator_obj, date: str=None):
    """Obtiene el ScheduleDay de un colaborador para una fecha específica"""
    tz_min5 = pytz.timezone('America/Bogota')
    
    date_now = timezone.now()
    date_now_local = date_now.astimezone(tz_min5)
    date = date or date_now_local.date()

    schedule_query = models.Schedule.objects.filter(
        colaborator=colaborator_obj,
        first_day_of_week__lte=date,
    ).order_by(
        '-first_day_of_week'
    ).select_related(
        'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'
    )
    
    if schedule_obj := schedule_query.first():
        delta_days = (date - schedule_obj.first_day_of_week).days
        
        day_mapping = {
            0: schedule_obj.monday,
            1: schedule_obj.tuesday,
            2: schedule_obj.wednesday,
            3: schedule_obj.thursday,
            4: schedule_obj.friday,
            5: schedule_obj.saturday,
            6: schedule_obj.sunday,
        }
        
        return day_mapping.get(delta_days, models.ScheduleDay.objects.none())
    
    return models.ScheduleDay.objects.none()


def get_schedule_days_bulk(colaborator_query: QuerySet[models.Colaborator], date: str = None) -> dict:
    """
    Obtiene el ScheduleDay de múltiples colaboradores para una fecha específica.
    
    Args:
        colaborator_query: QuerySet de colaboradores
        date: Fecha específica (opcional, por defecto es hoy)
    
    Returns:
        dict: {colaborator_id: ScheduleDay}
    """
    tz_min5 = pytz.timezone('America/Bogota')
    
    date_now = timezone.now()
    date_now_local = date_now.astimezone(tz_min5)
    date = date or date_now_local.date()

    # Obtener todos los schedules relevantes en una sola query
    schedules = models.Schedule.objects.filter(
        colaborator__in=colaborator_query,
        first_day_of_week__lte=date,
    ).select_related(
        'colaborator',
        'monday', 'monday__room',
        'tuesday', 'tuesday__room',
        'wednesday', 'wednesday__room',
        'thursday', 'thursday__room',
        'friday', 'friday__room',
        'saturday', 'saturday__room',
        'sunday', 'sunday__room',
    ).order_by('colaborator', '-first_day_of_week')

    # Agrupar por colaborador y tomar el schedule más reciente
    result = {}
    seen_colaborators = set()
    
    for schedule in schedules:
        if schedule.colaborator_id in seen_colaborators:
            continue
        
        seen_colaborators.add(schedule.colaborator_id)
        delta_days = (date - schedule.first_day_of_week).days
        
        day_mapping = {
            0: schedule.monday,
            1: schedule.tuesday,
            2: schedule.wednesday,
            3: schedule.thursday,
            4: schedule.friday,
            5: schedule.saturday,
            6: schedule.sunday,
        }
        
        schedule_day = day_mapping.get(delta_days)
        if schedule_day:
            result[schedule.colaborator_id] = schedule_day
    
    return result
