import gspread
import json
import random
from api import serializers
from dashboard import models
from django.conf import settings
from pandas import DataFrame


class ScheduleCreationError(Exception):
    pass


class ScheduleModule:

    def __init__(self) -> None:
        self.__schedule_room_rep_week = None
        self.colaborator_rep = None


    def __get_room_with_capacity(self, schedule_room_rep):
        # - Buscar cuales son las salas con disponibilidad
        schedule_room_with_capacity = list(filter(lambda room: len(room['colaborators']) < room['capacity'], schedule_room_rep))
        return schedule_room_with_capacity
    

    def __get_room_available_to_colaborator(self, colaborator_rep_obj, schedule_room_rep):
        # - Buscar las salas donde se puede sentar
        schedule_room_available2colaborator = list(filter(lambda room: room['name'] in colaborator_rep_obj['rooms'], schedule_room_rep))
        return schedule_room_available2colaborator
    

    def __get_room_with_same_company(self, colaborator_rep_obj, schedule_room_rep):
        # - Buscar en que salas hay Colaboradores que pertenezcan a la misma empresa
        schedule_room_with_same_company = []

        for schedule_room_i in schedule_room_rep:
            # - Si la sala esta vacia es una candidata para colocar al colaborador
            if not schedule_room_i['colaborators']:
                schedule_room_with_same_company.append(schedule_room_i.copy())
                continue
            
            # - Si la sala no esta vacia, buscar si hay alguien de la misma empresa
            for colaborator_rep_obj_i in schedule_room_i['colaborators']:
                # - Buscar si al menos algunos de los grupos que tienen el colaborator_rep_obj en la sala coincide en empresa
                for company in colaborator_rep_obj_i['company']:
                    if company in colaborator_rep_obj['company']:
                        schedule_room_with_same_company.append(schedule_room_i.copy())

        return schedule_room_with_same_company


    def __get_room_with_same_team(self, colaborator_rep_obj, schedule_room_rep):
        # - Buscar en que salas hay Colaboradores que sean de alguno de los equipos
        schedule_room_with_same_team = []

        for schedule_room_i in schedule_room_rep:
            # - Si la sala esta vacia es una candidata para colocar al colaborador
            if not schedule_room_i['colaborators']:
                schedule_room_with_same_team.append(schedule_room_i.copy())
                continue
            
            # - Si la sala no esta vacia, buscar si hay alguien del mismo equipo
            for colaborator_rep_obj_i in schedule_room_i['colaborators']:
                # - Buscar si al menos algunos de los grupos que tienen el colaborator_rep_obj en la sala, coincide en equipo
                for position in colaborator_rep_obj_i['position']:
                    if position in colaborator_rep_obj['position']:
                        schedule_room_with_same_team.append(schedule_room_i.copy())
        
        return schedule_room_with_same_team


    @staticmethod
    def get_spread_sheet_client_email():
        # Leer el client_email de las credenciales que maneja la aplicacion
        credentials_path = settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json'
        with open(credentials_path) as file:
            teamapp_spread_sheets_file = json.load(file)
        
        client_email = teamapp_spread_sheets_file['client_email']
        return client_email


    def __fill_schedule_per_day(self, schedule_room_rep_day: list[dict]) -> list[str]:
        """Completar las salas con el numero de colaboradores que se necesitan.

        Args:
            schedule_room_rep_day (list): Lista de salas del dia que se esta procesando.

        Returns:
            list: Lista de colaboradores que se necesitan para completar las salas.
        """
        # NOTE: Cada colaborador se repite el numero de veces que tiene la capacidad de la sala
        # Ejemplo: Si la sala tiene capacidad de 6, y el colaborador es de la sala 1, entonces se repite 6 veces
        # Si no hay colaborador, se agrega un placeholder '-'
        # para que el dataframe tenga la misma cantidad de filas por sala
        # y asi se pueda mostrar en la spread sheet
        some_day = []
        for room in schedule_room_rep_day:
            # Completar las salas con el numero de colaboradores que se necesitan
            for i in range(0, room['capacity']):
                try:
                    some_day.append(room['colaborators'][i]['user_name'])
                except IndexError:
                    # Si la sala no tiene suficientes colaboradores, agregar un placeholder
                    some_day.append('-')

        return some_day


    def get_df(self, schedule_room_rep_week_custom=None) -> DataFrame:

        # Validar que haya un horario creado
        if not schedule_room_rep_week_custom and not self.__schedule_room_rep_week:
            raise ScheduleCreationError("There is not a schedule created")
        
        # Allow to pass a custom schedule room representation week
        # to generate a dataframe from it
        schedule_room_rep_week_custom = schedule_room_rep_week_custom or self.__schedule_room_rep_week
        
        # Get all available rooms
        schedule_room_query = models.ScheduleRoom.objects.filter(
            available=True
        ).exclude(
            name='Virtual'
        )

        # Make list of rooms
        schedule_room_rep = serializers.ScheduleRoom(schedule_room_query, many=True).data
        rooms = []
        for schedule_room_obj_i in schedule_room_rep:
            rooms += [schedule_room_obj_i['name']] * schedule_room_obj_i['capacity']

        # List of colaborator to fill the schedule
        monday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Lunes'])
        tuesday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Martes'])
        wednesday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Miércoles'])
        thursday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Jueves'])
        friday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Viernes'])
        saturday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Sábado'])
        sunday = self.__fill_schedule_per_day(schedule_room_rep_week_custom['Domingo'])


        df = DataFrame(
            {
                'Room': rooms,
                'Lunes': monday,
                'Martes': tuesday,
                'Miércoles': wednesday,
                'Jueves': thursday,
                'Viernes': friday,
                'Sábado': saturday,
                'Domingo': sunday,
            }
        )

        return df


    def publish_preview_spread_sheet(self, df, spread_sheet_url_shared):
        """Mostrar horario en una spread sheet de google.

        Args:
            df (pandas.dataframe): dataframe a publicar en una Google Spread Sheet
            spread_sheet_url_shared (str): URL de la hoja en donde se va a escribir el dataframe.
        """
        
        # NOTE: La spread sheet se compartio previamente al correo que esta en el archivo
        # (settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json') sobre la llave 'client_email'

        # DOC: https://docs.gspread.org/en/latest/oauth2.html
        credentials_path = settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json'
        gc = gspread.service_account(filename=credentials_path)

        try:
            
            # DOC: https://docs.gspread.org/en/latest/user-guide.html#opening-a-spreadsheet
            sh = gc.open_by_url(spread_sheet_url_shared)
            worksheet = sh.sheet1
            google_response = worksheet.update([df.columns.values.tolist()] + df.values.tolist())
        except (gspread.exceptions.SpreadsheetNotFound, gspread.exceptions.APIError):
            client_email = ScheduleModule.get_spread_sheet_client_email()
            google_response = {
                'default_message': [
                    f"spread sheet must be shared with {client_email}"
                ]
            }

        return google_response
    

    def publish_collaborator_to_spread_sheet(self, spread_sheet_url_shared):
        """Publicar los colaboradores en la segunda hora de la spread sheet de google.

        Args:
            spread_sheet_url_shared (str): URL de la hoja en donde se va a escribir el dataframe.
        """
        # NOTE: Name of the first worksheet is 'Schedule'
        schedule_sheet_name = 'Hoja1' # TODO: Cambiar por el nombre de la hoja de schedule

        # Validate id self.colaborator_rep is not None
        if not self.colaborator_rep:
            raise ScheduleCreationError("There is not a schedule created")
        
        # DOC: https://docs.gspread.org/en/latest/oauth2.html
        credentials_path = settings.BASE_DIR / 'credentials' / 'teamapp-spread-sheets.json'
        gc = gspread.service_account(filename=credentials_path)
        try:
            # DOC: https://docs.gspread.org/en/latest/user-guide.html#opening-a-spreadsheet
            sh = gc.open_by_url(spread_sheet_url_shared)
            # Try to get the second worksheet, create if it doesn't exist
            try:
                worksheet = sh.get_worksheet(1)  # Get the second worksheet (index 1)
                if worksheet is None:
                    worksheet = sh.add_worksheet(title="Colaboradores", row=len(self.colaborator_rep) + 1, col="2")
            except gspread.exceptions.WorksheetNotFound:
                worksheet = sh.add_worksheet(title="Colaboradores", row=len(self.colaborator_rep) + 1, col="2")
            
            # Prepare data to write
            data_to_write = []
            for colaborator_rep_obj_i in self.colaborator_rep:
                data_to_write.append([
                    colaborator_rep_obj_i['user_name'],
                    f'=COUNTIF(\'{schedule_sheet_name}\'!A1:H{len(self.colaborator_rep)}, "{colaborator_rep_obj_i["user_name"]}")',
                ])
            
            worksheet.clear()
            google_response = worksheet.update([['User Name', 'Number of Days']] + data_to_write, value_input_option='USER_ENTERED')
        except (gspread.exceptions.SpreadsheetNotFound, gspread.exceptions.APIError):
            client_email = ScheduleModule.get_spread_sheet_client_email()
            google_response = {
                'default_message': [
                    f"spread sheet must be shared with {client_email}"
                ]
            }
        return google_response


    def __searcher(self, schedule_room_rep_week, validations_list: list, day_to_office_choosed: list, colaborator_rep_obj_i: dict):

        # 3.
        # Recorrer los días escogidos para ubicar al colaborador en las salas
        for day_i in day_to_office_choosed:
            schedule_room_rep_day = schedule_room_rep_week[day_i]

            # - Buscar cuales son las salas con disponibilidad
            schedule_room_with_same_constraint = self.__get_room_with_capacity(schedule_room_rep_day)
            if not schedule_room_with_same_constraint:
                continue

            # - Buscar las salas donde se puede sentar
            if 'available_room_to_colaborator' in validations_list:
                # - Buscar las salas donde se puede sentar
                schedule_room_available2colaborator = self.__get_room_available_to_colaborator(colaborator_rep_obj_i, schedule_room_with_same_constraint)
                if not schedule_room_available2colaborator:
                    continue
                
                # Tomar salas con salas en las que se pueda sentar el Colaborador
                schedule_room_with_same_constraint = schedule_room_available2colaborator

            if 'same_company' in validations_list:
                # - Buscar en que salas hay Colaboradores que pertenezcan a la misma empresa
                schedule_room_with_same_company = self.__get_room_with_same_company(colaborator_rep_obj_i, schedule_room_with_same_constraint)
                if not schedule_room_with_same_company:
                    continue

                # Tomar salas con colaboradores de la misma Company
                schedule_room_with_same_constraint = schedule_room_with_same_company
            
            if 'same_team' in validations_list:
                # - Buscar en que salas hay Colaboradores que sean de alguno de los equipos
                schedule_room_with_same_team = self.__get_room_with_same_team(colaborator_rep_obj_i, schedule_room_with_same_constraint)
                if not schedule_room_with_same_team:
                    continue
                
                # Tomar salas con colaboradores de el mismo equipo
                schedule_room_with_same_constraint = schedule_room_with_same_team


            # Tomar una sala con colaboradores de la ultimo grupo de constrins evaluado
            # 'same_company' or 'same_team'
            schedule_room_choosed = random.sample(schedule_room_with_same_constraint, 1)
            schedule_room_choosed = schedule_room_choosed[0]

            # - Buscar index de la sala para actualizarla con el nuevo colaborador
            room_index = next(
                (i for i, schedule_room_i in enumerate(schedule_room_rep_day) if schedule_room_i['id'] == schedule_room_choosed['id']),
                None
            )

            # - Agregar a colaborador a Sala encontrada
            schedule_room_rep_week[day_i][room_index]['colaborators'].append(colaborator_rep_obj_i.copy())

            # Quitar el de dia de la lista de dias de disponibilidad para que no lo tome en la iteracion del caso 2
            colaborator_rep_obj_i['number_of_days'] -= 1
            colaborator_rep_obj_i['day_to_office'].remove(day_i)

        return schedule_room_rep_week


    def __sorter(self, schedule_room_rep_week, day_name):
        # Ordenar las rooms del lunes según su capacidad y número de colaboradores

        schedule_room_rep_week_day = schedule_room_rep_week[day_name]
        schedule_room_rep_week_day_not_full = []
        for room_not_full in schedule_room_rep_week_day:
            if room_not_full['capacity'] != len(room_not_full['colaborators']):
                schedule_room_rep_week_day_not_full.append(room_not_full)

        schedule_room_rep_week_day_full = []
        for room_full in schedule_room_rep_week_day:
            if room_full['capacity'] == len(room_full['colaborators']):
                schedule_room_rep_week_day_full.append(room_full)


        # 1. Recorrer rooms con capacidad y buscar si se puede acomodar en esa rooms la gente que está en otra room que cumpla lo siguiente:
        # - Que la otra gente que está en otra room pueda estar en la que tiene cupos
        # - Que la otra gente sea de la misma company de los de la que están en la sala con capacidad disponible
        schedule_room_rep_week_day_sorted = []
        for room_not_full_i in schedule_room_rep_week_day_not_full:
            # Obtener capacidad disponible en la room_i
            available_capacity = room_not_full_i['capacity'] - len(room_not_full_i['colaborators'])

            # Buscar rooms fulled con menos o igual capacidad a la capacidad disponible en la sala no llena
            rooms_to_sort = list(filter(lambda room_full_j: room_full_j['capacity'] <= available_capacity and room_not_full_i['capacity'] > room_full_j['capacity'], schedule_room_rep_week_day_full))

            # Recorrer cada una de las salas llenas y que alcanzan en la actual room_i para saber si existe una con las siguientes caracteristicas:
            for room_k in rooms_to_sort:
                    # - Que cada uno de los que están en la sala room_j tengan la misma company que la gente de la room_i
                if all(colab['company'] == colab_i['company'] for colab_i in room_not_full_i['colaborators'] for colab in room_k['colaborators']):
                    
                    # - Que cada uno de los que están en la sala room_j se puedan sentar en la room_i
                    if all(room_not_full_i['name'] in colab['rooms'] for colab in room_k['colaborators']):
                        # Pasar collaborators de room_j a room_i
                        room_not_full_i['colaborators'] += room_k['colaborators']
                        # Quitar collaborators de room_j
                        room_k['colaborators'] = []
                        schedule_room_rep_week_day_sorted.append(room_not_full_i)
                        schedule_room_rep_week_day_sorted.append(room_k)
                        # Quitar room_k de la lista de rooms full
                        schedule_room_rep_week_day_full.pop(schedule_room_rep_week_day_full.index(room_k))
                        break

        # update schedule_room_rep_week_day with the sorted rooms
        for room_not_full_i in schedule_room_rep_week_day_sorted:
            schedule_room_rep_week_day[schedule_room_rep_week_day.index(room_not_full_i)] = room_not_full_i

        schedule_room_rep_week[day_name] = schedule_room_rep_week_day


        # Variable de control para ver cuantos colaboradores no se pudieron acomodar
        total_rooms_ordered = len(schedule_room_rep_week_day_sorted)

        if total_rooms_ordered == 0:
            return schedule_room_rep_week, total_rooms_ordered

        print(f"{day_name:<10} - Total Rooms Ordered: {total_rooms_ordered}")
        return self.__sorter(schedule_room_rep_week, day_name)


    def make(self):
        # 0. Tomar los colaboradores marcados como priorizados y que esten activos.
        # 1. Ordenar Colaboradores en orden ascendente de acuerdo al numero de dias que pueden ir
        # 2. Tomar el primer colaborador para buscar qué días esta dispuesto a venir (l, m, mi, j, v, s). Luego, de esos días, escoger
        # n días de acuerdo al numero de días que efectivamente puede venir.
        # 3. Recorrer los días escogidos
        # - Buscar cuales son las salas con disponibilidad.
        # - Buscar las salas donde se puede sentar.
        # - Buscar en que salas hay Colaboradores que pertenezcan a la misma empresa
        # - Buscar en que salas hay Colaboradores que sean de alguno de los equipos
        #   - Si no, hacer que se incluya al colaborador en cualquiera de las salas al azar
        # - Buscar index de la sala para actualizarla con el nuevo colaborador
        # - Al final, si la sala tiene diponibilidad, hay alguien de Solenium o Unergy y alguien del equipo, se situa al colaborador en la sala
        # 4. Repetir el paso 3 hasta lograr colocar al colaborador en los dias que le toco y en las salas que puede estar.

        collaborator_query_available = models.Colaborator.objects.filter(
            user__is_active=True
        ).exclude(
            position__isnull=True
        ).exclude(
            total_rooms=1,
            rooms__name='Virtual'
        ).exclude(
            number_of_days=0
        ).exclude(
            rooms=None
        ).exclude(
            monday=False,
            tuesday=False,
            wednesday=False,
            thursday=False,
            friday=False,
            saturday=False,
            sunday=False
        )

        # 0.
        colaborator_priorized_query = collaborator_query_available.filter(
            priorized=True
        ).order_by(
            '-total_rooms',
            '-number_of_days',
        )

        colaborator_priorized_rep:list = serializers.Colaborator(colaborator_priorized_query, many=True).data

        # 1. 
        colaborator_1_day_query = collaborator_query_available.filter(
            number_of_days=1
        ).exclude(
            pk__in=colaborator_priorized_query.values('pk') # Excluir los colaboradores priorizados
        ).order_by(
            '-total_rooms', # Ordenar de forma descendente para tomar el colaborador que en menos salas se puede sentar
            'number_of_days'
        )
        colaborator_1_day_rep:list = serializers.Colaborator(colaborator_1_day_query, many=True).data
        
        # 1.1.
        colaborator_n_day_query = collaborator_query_available.filter(
            number_of_days__gt=1
        ).exclude(
            pk__in=colaborator_priorized_query.values('pk') # Excluir los colaboradores priorizados
        ).order_by(
            '-total_rooms', # Ordenar de forma descendente para tomar el colaborador que en menos salas se puede sentar
            '?'
        )
        colaborator_n_day_rep:list = serializers.Colaborator(colaborator_n_day_query, many=True).data

        self.colaborator_rep = colaborator_priorized_rep + colaborator_1_day_rep + colaborator_n_day_rep

        schedule_room_query = models.ScheduleRoom.objects.filter(
            available=True
        ).exclude(
            name='Virtual'
        )

        self.__schedule_room_rep_week = {
            'Lunes': serializers.ScheduleRoom(schedule_room_query, many=True).data,
            'Martes': serializers.ScheduleRoom(schedule_room_query, many=True).data,
            'Miércoles': serializers.ScheduleRoom(schedule_room_query, many=True).data,
            'Jueves': serializers.ScheduleRoom(schedule_room_query, many=True).data,
            'Viernes': serializers.ScheduleRoom(schedule_room_query, many=True).data,
            'Sábado': serializers.ScheduleRoom(schedule_room_query, many=True).data,
            'Domingo': serializers.ScheduleRoom(schedule_room_query, many=True).data,
        }

        # CASE 1
        validations_list = ['available_room_to_colaborator', 'same_company', 'same_team']
        for colaborator_rep_obj_i in self.colaborator_rep:
            day_to_office_choosed = random.sample(colaborator_rep_obj_i['day_to_office'], colaborator_rep_obj_i['number_of_days']).copy()
            # 3.
            self.__schedule_room_rep_week = self.__searcher(self.__schedule_room_rep_week, validations_list, day_to_office_choosed, colaborator_rep_obj_i)
        
        # # Ordenar las rooms del lunes según su capacidad y número de colaboradores
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Lunes')
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Martes')
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Miércoles')
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Jueves')
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Viernes')
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Sábado')
        # self.__schedule_room_rep_week, total_rooms_ordered = self.__sorter(self.__schedule_room_rep_week, 'Domingo')

        # CASE 2
        validations_list = ['available_room_to_colaborator', 'same_company']
        for colaborator_rep_obj_i in self.colaborator_rep:
            day_to_office_choosed = random.sample(colaborator_rep_obj_i['day_to_office'], colaborator_rep_obj_i['number_of_days']).copy()

            # 3.
            self.__schedule_room_rep_week = self.__searcher(self.__schedule_room_rep_week, validations_list, day_to_office_choosed, colaborator_rep_obj_i)

        # CASE 3
        validations_list = ['available_room_to_colaborator']
        for colaborator_rep_obj_i in self.colaborator_rep:
            day_to_office_choosed = random.sample(colaborator_rep_obj_i['day_to_office'], colaborator_rep_obj_i['number_of_days']).copy()

            # 3.
            self.__schedule_room_rep_week = self.__searcher(self.__schedule_room_rep_week, validations_list, day_to_office_choosed, colaborator_rep_obj_i)


        return self.__schedule_room_rep_week, self.colaborator_rep
