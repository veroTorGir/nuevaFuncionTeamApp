import logging
from api.utils import schedule_module, time_management
from dashboard import models, utils
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Q, F, Count, Value
from django.db.models.functions import Concat
from django.http import HttpResponse, FileResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode as uid_decoder
from rest_framework.authentication import BasicAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import viewsets, views, status
from rest_framework_simplejwt.authentication import JWTAuthentication
from store import models as store_models
from schedule_employees.try_schedule import OfficeAllocationService, SolverConfig

# from trello import TrelloClient
from . import serializers

logger = logging.getLogger(__name__)


def index_admin(request):
    return render(request, "dashboard/admin.html")


def reset_password(request, uidb64=None, token=None, *args, **kwargs):
    """
    View to reset the password of a user using uidb64 and token.
    Compatible with Django's password reset flow.
    """
    # validate if uidb64 and token are used
    if not uidb64 or not token:
        return HttpResponse(status=404)

    # decode uidb64 to get the user id
    User = get_user_model()
    try:
        uid = force_str(uid_decoder(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        # If the uidb64 is invalid or the user does not exist, return 403
        return HttpResponse(status=403)

    # validate the token
    if not default_token_generator.check_token(user, token):
        # If the token is invalid, return 403
        return HttpResponse(status=403)

    # send uidb64 and token in the context to the template
    context = {
        "uidb64": uidb64,
        "token": token,
    }
    # The method is GET, so we render the template
    if request.method == "GET":
        return render(request, "dashboard/resetPassword.html", context)

    # Not found page
    return HttpResponse(status=404)


class Area(viewsets.ReadOnlyModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated,)
    queryset = models.Area.objects.all()
    serializer_class = serializers.Area


class Colaborator(viewsets.ReadOnlyModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated,)
    queryset = models.Colaborator.objects.filter(user__is_active=True)
    serializer_class = serializers.Colaborator

    def get_queryset(self):
        queryset = super().get_queryset()
        full_name_qp = self.request.query_params.get("full_name")
        from_qp = self.request.query_params.get("from")

        if full_name_qp:
            queryset = queryset.annotate(
                full_name=Concat("user__first_name", Value(" "), "user__last_name")
            ).filter(full_name__contains=full_name_qp)
        elif (
            from_qp == "me"
        ):  # NOTE: Temporal para soportar la plataforma en desktop y mobile
            queryset = queryset.filter(user=self.request.user)

        return queryset

    @action(detail=True, methods=["GET"])
    def balance(self, request, pk=None):
        colaborator = self.get_object()
        balance_obj = store_models.Balance.objects.get(colaborator=colaborator)
        serializer = serializers.Balance(balance_obj)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=True, methods=["POST"], serializer_class=serializers.ColaboratorRechargue
    )
    def rechargue(self, request, pk=None):
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            colaborator = self.get_object()
            balance_obj = store_models.Balance.objects.get(colaborator=colaborator)

            store_models.BalanceTransaction.objects.create(
                balance=balance_obj,
                type=store_models.BalanceTransaction.TP_RECHARGE,
                value=serializer.data["value"],
            )

            balance_obj.value += serializer.data["value"]
            balance_obj.save()

            serializer_out = serializers.Balance(balance_obj)

            utils.discord_notification_balance(balance_obj)

            return Response(serializer_out.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["GET"], serializer_class=serializers.Schedule)
    def schedule(self, request, pk=None):
        colaborator_obj = self.get_object()

        now_date = timezone.localtime(timezone.now()).date()

        # Obtener nombre del día
        day_name_of_week = time_management.get_day_name_of_week(now_date)
        query = {f"{day_name_of_week}__day": now_date}

        shcedule_query = models.Schedule.objects.filter(**query).filter(colaborator=pk)

        serializer_out = self.get_serializer(shcedule_query, many=True)
        return Response(serializer_out.data, status=status.HTTP_200_OK)

    @action(
        detail=True,
        methods=["GET", "POST"],
        serializer_class=serializers.ColaboratorScheduleDay,
    )
    def food(self, request, pk=None):
        colaborator_obj = self.get_object()
        schedule_day_obj = utils.get_schedule_day(colaborator_obj)

        # Validar que se haya encontrado un schedule_day_obj para actualizarlo
        if schedule_day_obj:
            if self.request.method == "GET":
                serializer = self.get_serializer(schedule_day_obj)

            else:
                serializer = self.get_serializer(
                    schedule_day_obj, data=request.data, partial=True
                )
                serializer.is_valid(raise_exception=True)
                serializer.save()
                serializer.pubish_to_colaborators(serializer.data)

            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response({}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["GET"], serializer_class=serializers.FoodRequestLimit)
    def food_request_limit(self, request, pk=None):
        colaborator_obj = self.get_object()
        food_request_limit_obj = models.FoodRequestLimit.objects.get(
            colaborator=colaborator_obj
        )
        food_request_limit_rep = self.get_serializer(food_request_limit_obj)
        return Response(food_request_limit_rep.data)


class Schedule(viewsets.ReadOnlyModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated,)
    queryset = models.Schedule.objects.all()
    serializer_class = serializers.Schedule

    @action(
        detail=False, methods=["POST"], serializer_class=serializers.ScheduleUploadExcel
    )
    def upload_excel(self, request, pk=None):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["GET"], serializer_class=serializers.ScheduleToday)
    def today(self, request, pk=None):
        from django.utils import timezone

        now_date = timezone.localtime(timezone.now()).date()

        # Obtener nombre del día
        day_name_of_week = time_management.get_day_name_of_week(now_date)
        query = {f"{day_name_of_week}__day": now_date}

        shcedule_query = (
            models.Schedule.objects.filter(**query)
            .values(f"{day_name_of_week}__room__name")
            .annotate(
                room_name=F(f"{day_name_of_week}__room__name"),
                room_capacity=F(f"{day_name_of_week}__room__capacity"),
                room_occupied=Count(f"{day_name_of_week}__room__name"),
            )
        )

        serializer_out = self.get_serializer(shcedule_query, many=True)

        return Response(serializer_out.data)

    @action(detail=False, methods=["GET"], serializer_class=serializers.ScheduleRoom)
    def rooms(self, request, pk=None):
        schedule_room_query = models.ScheduleRoom.objects.filter(available=True)
        serializer_out = self.get_serializer(schedule_room_query, many=True)
        return Response(serializer_out.data)

    @action(
        detail=False,
        methods=["GET", "POST"],
        serializer_class=serializers.ScheduleGeneratePreview,
    )
    def generate_preview(self, request, pk=None):
        # GET: Obtener client_email de para poder compartir la hoja de donde se quiere ver la vista previa
        if request.method == "GET":
            try:
                logger.info("Getting spread sheet client email...")
                client_email = (
                    schedule_module.ScheduleModule.get_spread_sheet_client_email()
                )
                logger.info(f"Client email retrieved: {client_email}")
                context = {"client_email": client_email}
                return Response(context)
            except Exception as e:
                logger.error(f"Error getting client email: {str(e)}", exc_info=True)
                return Response(
                    {"error": "Failed to get client email", "detail": str(e)},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        # POST: Generar horario y mostrarlo en una google spread sheet
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            logger.info("Making schedule...")
            # Making schedule
            schedule_module_obj = schedule_module.ScheduleModule()
            schedule_room_rep_week, colaborator_rep = schedule_module_obj.make()
            df = schedule_module_obj.get_df(
                schedule_room_rep_week_custom=schedule_room_rep_week
            )
            google_response = schedule_module_obj.publish_preview_spread_sheet(
                df, serializer.data.get("spread_sheet_url_shared")
            )
            # Create a second sheet with the list of collaborators
            google_response1 = schedule_module_obj.publish_collaborator_to_spread_sheet(
                serializer.data.get("spread_sheet_url_shared")
            )
            logger.info("Schedule published successfully")
            return Response([google_response, google_response1])
        except Exception as e:
            logger.error(f"Error generating preview: {str(e)}", exc_info=True)
            return Response(
                {"error": "Failed to generate preview", "detail": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class Task(viewsets.ModelViewSet):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)
    queryset = models.Task.objects.all()
    serializer_class = serializers.Task

    @action(
        detail=False, methods=["POST"], authentication_classes=[], permission_classes=[]
    )
    def callback(self, request):
        user = request.data["user"]

        # TODO: Implementar la actualización de tareas con nueva versión de Trello
        # client = TrelloClient(
        #     api_key='6ce38b5b342ad4cee4437ecd5dfa1442',
        #     api_secret='62876aaa4d230a898a05cc76b3719fa0730f41417acc1231db1275432e0374db',
        #     token='8da3cd03bf2ad4c2d3b2d0e5ffead8c64aaa2cc176b4fd8ff4c2634083062dab',
        # )

        # tablero = utils.obtener_tablero_por_nombre(client, "Retos Semanales")
        # progress = utils.reporte_progreso(tablero, user)

        # task_update = []
        # for username, report in progress.items():
        #     try:
        #         task = models.Task.objects.get(user__username=username)
        #         task.percentage = 100*report['progreso']
        #         task.hours = report['horas_planeadas']
        #         task_update.append(task)
        #         logger.debug(f"[{username}][{task.percentage}][{task.hours}] actualizado")
        #     except models.Task.DoesNotExist:
        #         logger.debug(f"[{username}] sin registro en base de datos")

        # models.Task.objects.bulk_update(task_update,
        #     [
        #         'percentage',
        #         'hours'
        #     ]
        # )

        # NOTE: Objeto de prueba
        progress = {
            "__Progreso General Equipo__": {
                "progreso": "progreso_equipo",
                "nombre": "nombre_persona",
                "horas_planeadas_ejecutadas": "horas_planeadas_ejecutadas",
                "horas_adicionales_ejecutadas": "horas_adicionales_ejecutadas",
                "horas_planeadas": "horas_planeadas",
                "horas_adicionales": "horas_adicionales",
                "str": "str_reporte_equipo",
            }
        }

        return Response(progress, status=200)


class DownloadSchedule(views.APIView):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        try:
            # Create the service instance with default configuration
            service = OfficeAllocationService(config=SolverConfig())

            # Solve the allocation problem
            result = service.solve()

            if result is None:
                return Response(
                    {"error": "No feasible solution found for the schedule"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
            allocation, room_places = result

            # Write allocation to a temporary Excel file
            excel_file_path = service.write_allocation_to_excel(allocation, room_places)

            # Return the file as a FileResponse
            response = FileResponse(
                open(excel_file_path, "rb"),
                as_attachment=True,
                filename="horario.xlsx",
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            return response

        except ValueError as e:
            logger.error(f"ValueError generating schedule: {str(e)}", exc_info=True)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error downloading schedule: {str(e)}", exc_info=True)
            return Response(
                {"error": "Failed to generate schedule", "detail": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
