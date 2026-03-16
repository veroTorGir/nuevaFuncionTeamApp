from django.contrib import admin
from django.contrib.auth import models as auth_models
from django.db.models import Value
from django.db.models.functions import Concat
from django.http import FileResponse
from django.urls import path
from dashboard import models
from dashboard.actions import colaborator as colaborator_actions
from dashboard.admin_filters import ColaboratorIsActiveListFilter
from store import models as store_models
from schedule_employees.try_schedule import OfficeAllocationService, SolverConfig
from api.utils import discord as discord_utils
from dashboard.tasks import generate_schedule_and_dm


@admin.register(models.Area)
class Area(admin.ModelAdmin):
    list_display = [
        'id',
        'name'
    ]


@admin.register(models.Colaborator)
class Colaborator(admin.ModelAdmin):
    change_list_template = "admin/dashboard/colaborator/change_list.html"
    list_display = [
        'id',
        'full_name',
        'user',
        'days_of_week',
        'priorized',
        'in_game_service',
        'in_el_fiestas_service',
        'public_key',
        'birthday',
        'discord_id',
        'document',
    ]
    list_filter = [
        ColaboratorIsActiveListFilter,
        'priorized',
        'lead',
        'company'
    ]
    search_fields = [
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'public_key',
        'document_number',
        'discord_id'
    ]
    raw_id_fields = [
        'user',
        'lead_by',
    ]
    # m2m fields
    readonly_fields = ['in_game_service', 'in_el_fiestas_service']
    filter_horizontal = ['company', 'position', 'doors', 'rooms']
    fieldsets = (
        (
            'Informacion de usuario.',
            {
                'classes': ('wide', 'extrapretty'),
                'fields':(
                    ('user', 'public_key', 'discord_id', ),
                    ('in_game_service', 'in_el_fiestas_service'),
                    ('profile_picture', 'gender'),
                    ('document_type', 'document_number', 'birthday', ),
                    ('phone', 'place'),
                    ('lead_by', 'lead', ),
                    ("schedule_user",),
                    ('company', 'position', ),
                    ('doors',),
                )
            }
        ),
        (
            'Días en los que puede ir a la Colaboratec',
            {
                'classes': ('wide', 'extrapretty'),
                'fields':(
                    ('priorized',),
                    ('number_of_days', ),
                    ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'),
                )
            }
        ),
        (
            'Salas en las que puede estar',
            {
                'fields':(
                    'rooms',
                )
            }
        ),
    )

    # Display

    @admin.display(
        description='Full Name',
        ordering=Concat('first_name', Value(' '), 'last_name')
    )
    def full_name(self, obj):
        return obj.user.get_full_name()


    @admin.display(
        description='Dias para ir a la ofi',
    )
    def days_of_week(self, obj):
        list_days = []
        if obj.monday:
            list_days.append("Lunes")
        if obj.tuesday:
            list_days.append("Martes")
        if obj.wednesday:
            list_days.append("Miercoles")
        if obj.thursday:
            list_days.append("Jueves")
        if obj.friday:
            list_days.append("Viernes")
        if obj.saturday:
            list_days.append("Sabado")
        if obj.sunday:
            list_days.append("Domingo")
        text = ', '.join(list_days)

        text = f"{obj.number_of_days} días - {text}"
        return text


    @admin.display(
        description='Document'
    )
    def document(self, obj):
        return f"{obj.document_type.upper()}: {obj.document_number}"

    # Actions
    actions = [
        "deactive_user",
        "active_user",
        "publish_colaborator_to_gaming_service",
        "publish_colaborator_to_el_fiestas_service",
        "create_default_schedule",
        "download_schedule",
        "send_schedule_to_discord",
    ]

    @admin.action(description="Desactivar usuario")
    def deactive_user(self, request, queryset):
        user_query = auth_models.User.objects.filter(pk__in=queryset.values('user'))
        user_query.update(is_active=False)

    @admin.action(description="Activar usuario")
    def active_user(self, request, queryset):
        user_query = auth_models.User.objects.filter(pk__in=queryset.values('user'))
        user_query.update(is_active=True)

    @admin.action(description="Registrar en Ottis y Pow")
    def publish_colaborator_to_gaming_service(self, request, queryset):
        return colaborator_actions.publish_colaborator_to_gaming_service(self, request, queryset)

    @admin.action(description="Registrar en el fiestas")
    def publish_colaborator_to_el_fiestas_service(self, request, queryset):
        return colaborator_actions.publish_colaborator_to_el_fiestas_service(self, request, queryset)

    @admin.action(description="Crear horario por defecto")
    def create_default_schedule(self, request, queryset):
        return colaborator_actions.create_default_schedule(self, request, queryset)

    @admin.action(description="Descargar horario en Excel")
    def download_schedule(self, request, queryset):
        """
        Genera y descarga el horario de asignación de oficinas en formato Excel.
        """
        try:
            # Create the service instance with default configuration
            service = OfficeAllocationService(config=SolverConfig())

            # Solve the allocation problem
            result = service.solve()

            if result is None:
                self.message_user(request, "No se encontró una solución factible para el horario.", level="error")
                return None

            allocation, room_places = result

            # Write allocation to a temporary Excel file
            excel_file_path = service.write_allocation_to_excel(allocation, room_places)

            # Return the file as a FileResponse
            response = FileResponse(
                open(excel_file_path, 'rb'),
                as_attachment=True,
                filename='horario.xlsx',
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            return response

        except ValueError as e:
            self.message_user(request, f"Error al generar el horario: {str(e)}", level="error")
            return None
        except Exception as e:
            self.message_user(request, f"Error inesperado al descargar el horario: {str(e)}", level="error")
            return None

    @admin.action(description="Enviar horario por Discord a los seleccionados")
    def send_schedule_to_discord(self, request, queryset):
        try:
            collaborators = queryset.exclude(discord_id__isnull=True).exclude(discord_id__exact='')
            if not collaborators.exists():
                self.message_user(request, "No hay colaboradores seleccionados con discord_id.", level="warning")
                return None

            # Encolar tarea Celery para generar el horario y enviar DMs
            colaborator_ids = list(collaborators.values_list('id', flat=True))
            generate_schedule_and_dm.delay(colaborator_ids)
            self.message_user(
                request,
                f"Se ha encolado la tarea para generar el horario y enviar DMs a {len(colaborator_ids)} colaborador(es).",
                level="info"
            )
        except Exception as e:
            self.message_user(request, f"Error al encolar la tarea de envío del horario por Discord: {str(e)}", level="error")
            return None

    # Inlines

    class BalanceInline(admin.TabularInline):
        model = store_models.Balance
        # extra = 1
        exclude = ["user"]

    class TaksInline(admin.TabularInline):
        model = models.Task
        # extra = 1

    inlines = [
        BalanceInline,
        TaksInline,
    ]

    def get_urls(self):
        """
        Agregar URLs personalizadas para descargar el horario.
        """
        urls = super().get_urls()
        custom_urls = [
            path(
                'download-schedule/',
                self.admin_site.admin_view(self.download_schedule_view),
                name='dashboard_colaborator_download_schedule',
            ),
        ]
        return custom_urls + urls

    def download_schedule_view(self, request):
        """
        Vista personalizada para descargar el horario.
        """
        try:
            # Create the service instance with default configuration
            service = OfficeAllocationService(config=SolverConfig())

            # Solve the allocation problem
            result = service.solve()

            if result is None:
                self.message_user(request, "No se encontró una solución factible para el horario.", level="error")
                return FileResponse(
                    open(__file__, 'rb'),
                    as_attachment=False,
                    content_type='text/plain'
                )

            allocation, room_places = result

            # Write allocation to a temporary Excel file
            excel_file_path = service.write_allocation_to_excel(allocation, room_places)

            # Return the file as a FileResponse
            return FileResponse(
                open(excel_file_path, 'rb'),
                as_attachment=True,
                filename='horario.xlsx',
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )

        except ValueError as e:
            self.message_user(request, f"Error al generar el horario: {str(e)}", level="error")
            return FileResponse(
                open(__file__, 'rb'),
                as_attachment=False,
                content_type='text/plain'
            )
        except Exception as e:
            self.message_user(request, f"Error inesperado al descargar el horario: {str(e)}", level="error")
            return FileResponse(
                open(__file__, 'rb'),
                as_attachment=False,
                content_type='text/plain'
            )


@admin.register(models.Company)
class Company(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'logo',
        'primary_color',
        'secondary_color',
    ]
    list_editable = [
        'primary_color',
        'secondary_color',
    ]


@admin.register(models.Country)
class Country(admin.ModelAdmin):
    list_display = [
        'id',
        'name'
    ]


@admin.register(models.Department)
class Department(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'country',
        'postal_code',
    ]


@admin.register(models.Door)
class Door(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'company',
        'mqtt_host',
        'mqtt_port',
        'mqtt_prefix',
        'mqtt_channel',
        'created_at',
        'updated_at',
    ]

    readonly_fields = [
        'totp_key'
    ]


@admin.register(models.DoorOpenEvent)
class DoorOpenEvent(admin.ModelAdmin):
    list_display = [
        'id',
        'colaborator',
        'door',
        'date',
    ]
    raw_id_fields = ['colaborator', 'door']
    search_fields = [
        'colaborator__user__username',
        'colaborator__user__first_name',
        'colaborator__user__last_name',
        'colaborator__user__email',
        'colaborator__public_key',
        'colaborator__document_number',
        'colaborator__discord_id'
    ]
    list_filter = [
        'door'
    ]


@admin.register(models.FoodRequestLimit)
class FoodRequestLimit(admin.ModelAdmin):
    list_display = [
        'id',
        'colaborator',
        'monday_breakfast',
        'monday_lunch',
        'monday_dinner',
        'tuesday_breakfast',
        'tuesday_lunch',
        'tuesday_dinner',
        'wednesday_breakfast',
        'wednesday_lunch',
        'wednesday_dinner',
        'thursday_breakfast',
        'thursday_lunch',
        'thursday_dinner',
        'friday_breakfast',
        'friday_lunch',
        'friday_dinner',
        'saturday_breakfast',
        'saturday_lunch',
        'saturday_dinner',
        'sunday_breakfast',
        'sunday_lunch',
        'sunday_dinner',
        'created_at',
        'updated_at',
    ]
    raw_id_fields = ['colaborator']
    fieldsets = (
        ('Límites por día', {
            "classes": ["wide", "extrapretty"],
            'fields': (
                'colaborator',
                (
                    'monday_breakfast',
                    'monday_lunch',
                    'monday_dinner',
                ),
                (
                    'tuesday_breakfast',
                    'tuesday_lunch',
                    'tuesday_dinner',
                ),
                (
                    'wednesday_breakfast',
                    'wednesday_lunch',
                    'wednesday_dinner',
                ),
                (
                    'thursday_breakfast',
                    'thursday_lunch',
                    'thursday_dinner',
                ),
                (
                    'friday_breakfast',
                    'friday_lunch',
                    'friday_dinner',
                ),
                (
                    'saturday_breakfast',
                    'saturday_lunch',
                    'saturday_dinner',
                ),
                (
                    'sunday_breakfast',
                    'sunday_lunch',
                    'sunday_dinner',
                )
            )
        }),
    )


@admin.register(models.Place)
class Place(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'department',
        'postal_code',
    ]


@admin.register(models.Position)
class Position(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'area_fk'
    ]


@admin.register(models.Schedule)
class Schedule(admin.ModelAdmin):
    list_display = [
        'id',
        'colaborator',
        'first_day_of_week',
        'monday',
        'tuesday',
        'wednesday',
        'thursday',
        'friday',
        'saturday',
        'sunday',
    ]
    list_filter = (
        'first_day_of_week',
    )
    raw_id_fields = [
        'colaborator',
        'monday',
        'tuesday',
        'wednesday',
        'thursday',
        'friday',
        'saturday',
        'sunday',
    ]
    search_fields = [
        'colaborator__user__username',
        'colaborator__user__first_name',
        'colaborator__user__last_name',
        'colaborator__user__email',
        'colaborator__public_key',
        'colaborator__document_number',
        'colaborator__discord_id'
    ]



@admin.register(models.ScheduleDay)
class ScheduleDay(admin.ModelAdmin):
    list_display = [
        'id',
        'day',
        'room',
        'breakfast',
        'breakfast_vegan',
        'lunch',
        'lunch_vegan',
        'dinner',
        'dinner_vegan',
    ]
    raw_id_fields = ['room']


@admin.register(models.ScheduleRoom)
class ScheduleRoom(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'picture',
        'order',
        'capacity',
        'available',
    ]

    list_editable = ['order', 'capacity', 'available']
    raw_id_fields = ['place']


@admin.register(models.Task)
class Task(admin.ModelAdmin):
    list_display = ['colaborator', 'percentage', 'hours', 'last_update']
    list_editable = ['percentage', 'hours']
