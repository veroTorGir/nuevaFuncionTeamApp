import openpyxl
from dashboard import models
from django.db.models import Value
from django.db.models.functions import Concat, Trim


# Lectura de archivo
wb = openpyxl.open('../data/ReglasPuestos.xlsx', 'r')
worksheet = wb['Hoja2']

i = 0
for r in worksheet.iter_rows():
    # Validacion porque el documento tiene header hasta la segunda fila
    if i > 1:
        name = r[0].value
        
        # Restriccion 1
        number_of_days = r[1].value
        
        # Restriccion 2
        monday = bool(r[2].value)
        tuesday = bool(r[3].value)
        wednesday = bool(r[4].value)
        thursday = bool(r[5].value)
        friday = bool(r[6].value)

        # Restriccion 3 - Salas
        schedule_room_solenium_pk = 6 if bool(r[7].value) else None
        schedule_room_zentrack_pk = 4 if bool(r[8].value) else None
        schedule_room_quoia_pk = 3 if bool(r[9].value) else None
        schedule_room_quoia2_pk = 11 if bool(r[10].value) else None 
        schedule_room_sala_pk = 7 if bool(r[11].value) else None
        schedule_room_hamaca_pk = 8 if bool(r[12].value) else None
        schedule_room_unergym1_pk = 2 if bool(r[13].value) else None
        schedule_room_unergym2_pk = 13 if bool(r[14].value) else None
        schedule_room_unergym_indi_pk = 10 if bool(r[15].value) else None

        # Restriccion 4 - Empresa
        company_solenium_pk = 1 if bool(r[16].value) else None
        company_unergy_pk = 2 if bool(r[17].value) else None

        # Restriccion 5 - Equipos
        front = 11 if bool(r[18].value) else None
        back = 2 if bool(r[19].value) else None
        product = 12 if bool(r[20].value) else None
        leader = 1 if bool(r[21].value) else None
        firm_hard = 3 if bool(r[22].value) else None
        bussines_hard = 6 if bool(r[23].value) else None
        institucional = 13 if bool(r[24].value) else None
        retail = 14 if bool(r[25].value) else None
        admin = 7 if bool(r[26].value) else None
        epc = 5 if bool(r[27].value) else None
        ai = 4 if bool(r[28].value) else None
        cripto = 15 if bool(r[29].value) else None
        hydrogen = 16 if bool(r[30].value) else None
        op = 17 if bool(r[31].value) else None
        mcre = 18 if bool(r[32].value) else None
        marketing = 8 if bool(r[33].value) else None



        # Validacion para que no recorra filas nulas
        if name:
            # Buscar objeto colaborador para actualizar los atributos de restriccion
            colaborator_query = models.Colaborator.objects.annotate(
                full_name_tmp=Concat('user__first_name', Value(' '), 'user__last_name')
            ).annotate(
                full_name=Trim('full_name_tmp')
            ).filter(
                full_name=name
            ).values('pk')

            if 0 < colaborator_query.count() < 2:
                colaborator_obj = models.Colaborator.objects.get(
                    pk=colaborator_query[0]['pk']
                )
                
                # R1
                colaborator_obj.number_of_days = int(number_of_days)
                
                # R2
                colaborator_obj.monday = monday
                colaborator_obj.tuesday = tuesday
                colaborator_obj.wednesday = wednesday
                colaborator_obj.thursday = thursday
                colaborator_obj.friday = friday
                
                # R3
                schedule_room_query = models.ScheduleRoom.objects.filter(
                    pk__in=[
                        schedule_room_solenium_pk,
                        schedule_room_zentrack_pk,
                        schedule_room_quoia_pk,
                        schedule_room_quoia2_pk,
                        schedule_room_sala_pk,
                        schedule_room_hamaca_pk,
                        schedule_room_unergym1_pk,
                        schedule_room_unergym2_pk,
                        schedule_room_unergym_indi_pk,
                    ]
                )
                colaborator_obj.rooms.set(schedule_room_query)
                
                # R4
                company_query = models.Company.objects.filter(
                    pk__in=[
                        company_solenium_pk,
                        company_unergy_pk
                    ]
                )
                colaborator_obj.company.set(company_query)
                
                # R5
                position_query = models.Position.objects.filter(
                    area_fk__pk__in=[
                        front,
                        back,
                        product,
                        leader,
                        firm_hard,
                        bussines_hard,
                        institucional,
                        retail,
                        admin,
                        epc,
                        ai,
                        cripto,
                        hydrogen,
                        op,
                        mcre,
                        marketing,
                    ]
                )
                colaborator_obj.position.set(position_query)

                colaborator_obj.save()

        else:
            break

    i += 1


