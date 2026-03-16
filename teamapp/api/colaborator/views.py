import logging
from api.utils import time_management, colaborator as utils_colabotator
from api.colaborator import (
    serializers as api_colaborator_serializers,
    permissions as api_colaborator_permissions
)
from dashboard import models, utils
from django.db.models import Value
from django.db.models.functions import Concat
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets, status
from rest_framework.authentication import BasicAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from store import models as store_models
from dashboard import serializers

logger = logging.getLogger(__name__)


class Colaborator(viewsets.ReadOnlyModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated, api_colaborator_permissions.IsColaboratorOwner)
    queryset = models.Colaborator.objects.filter(
        user__is_active=True
    )
    serializer_class = serializers.Colaborator
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['discord_id']
    search_fields = ['user__first_name', 'user__last_name']

    def get_permissions(self):
        """
        Override permissions based on action.
        """
        if self.action in ['recharge_uwatts']:
            # Public endpoints don't need authentication
            return []
        elif self.action in ['create_profile', 'list', 'retrieve']:
            # List and retrieve only require authentication
            return [IsAuthenticated()]
        else:
            # Other actions require ownership
            return [IsAuthenticated(), api_colaborator_permissions.IsColaboratorOwner()]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        full_name_qp = self.request.query_params.get('full_name') # TODO: Quitar cuando se use el filtro search_fields
        from_qp = self.request.query_params.get('from')
        
        if full_name_qp:
            # TODO: Quitar cuando se use el filtro search_fields
            queryset = queryset.annotate(
                full_name=Concat('user__first_name', Value(' '), 'user__last_name')
            ).filter(
                full_name=full_name_qp
            )
        elif from_qp == 'me': # NOTE: Temporal para soportar la plataforma en desktop y mobile
            queryset = queryset.filter(user=self.request.user)
        elif self.request.user.groups.filter(name='colaborator').exists():
            queryset = queryset.filter(user=self.request.user)
        elif self.request.user.groups.filter(name='hodoor').exists():
            pass
        else:
            queryset = models.Colaborator.objects.none()

        return queryset


    @action(
        detail=False,
        methods=['POST'],
        serializer_class=api_colaborator_serializers.ColaboratorCreateProfile
    )
    def create_basic_profile(self, request, pk=None):
        user_obj = self.request.user
        serializers_obj = self.get_serializer(
            data=request.data,
            context={'user_obj': user_obj}
        )
        serializers_obj.is_valid(raise_exception=True)
        serializers_obj.save()
        return Response(serializers_obj.data, status=status.HTTP_201_CREATED)


    @action(detail=True, methods=['PATCH'], serializer_class=api_colaborator_serializers.ColaboratorUpdateProfile)
    def update_profile(self, request, pk=None):
        colaborator_obj = self.get_object()
        serializer = self.get_serializer(colaborator_obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


    @action(detail=True, methods=['GET'])
    def balance(self, request, pk=None):
        colaborator = self.get_object()
        balance_obj = store_models.Balance.objects.get(colaborator=colaborator)
        serializer = serializers.Balance(balance_obj)
        return Response(serializer.data, status=status.HTTP_200_OK)


    @action(detail=True, methods=['POST'], serializer_class=serializers.ColaboratorRechargue)
    def rechargue(self, request, pk=None):
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            colaborator_obj = self.get_object()
            balance_obj, balance_transaction_obj = utils_colabotator.recharge_balance(
                colaborator_obj=colaborator_obj,
                currency_code='COP',
                amount=serializer.data['value']
            )

            serializer_out = serializers.Balance(balance_obj)
            
            utils.discord_notification_balance(balance_obj)
            
            return Response(serializer_out.data, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    
    @action(
        detail=False,
        methods=['POST'],
        authentication_classes=[],
        permission_classes=[],
        serializer_class=api_colaborator_serializers.UWattEvent)
    def recharge_uwatts(self, request, pk=None):
        raw_body = str(self.request.body, self.request.encoding or "utf-8")

        uwatt_event_rep = self.get_serializer(
            data=request.data,
            context={
                'body_raw': raw_body,
                'signature': self.request.headers['x-alchemy-signature']
            }
        )

        if uwatt_event_rep.is_valid():
            uwatt_event_rep.save()
            
            return Response({"status": "received"}, status=status.HTTP_200_OK)
        
        return Response(uwatt_event_rep.errors, status=status.HTTP_400_BAD_REQUEST)


    @action(detail=True, methods=['GET'], serializer_class=serializers.Schedule)
    def schedule(self, request, pk=None):
        colaborator_obj = self.get_object()
        
        now_date = timezone.localtime(timezone.now()).date()

        # Obtener nombre del día
        day_name_of_week = time_management.get_day_name_of_week(now_date)
        query = {f'{day_name_of_week}__day': now_date}

        shcedule_query = models.Schedule.objects.filter(
            **query
        ).filter(colaborator=pk)

        serializer_out = self.get_serializer(shcedule_query, many=True)
        return Response(serializer_out.data, status=status.HTTP_200_OK)


    @action(detail=True, methods=['GET', 'POST'], serializer_class=serializers.ColaboratorScheduleDay)
    def food(self, request, pk=None):
        colaborator_obj = self.get_object()
        schedule_day_obj = utils.get_schedule_day(colaborator_obj)
        
        # Validar que se haya encontrado un schedule_day_obj para actualizarlo
        if schedule_day_obj:
            if self.request.method == 'GET':
                serializer = self.get_serializer(schedule_day_obj)

            else:
                serializer = self.get_serializer(
                    schedule_day_obj,
                    data=request.data,
                    partial=True
                )
                serializer.is_valid(raise_exception=True)
                serializer.save()
                serializer.pubish_to_colaborators(serializer.data)
                
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response({}, status=status.HTTP_400_BAD_REQUEST)


    @action(detail=True, methods=['GET'], serializer_class=serializers.FoodRequestLimit)
    def food_request_limit(self, request, pk=None):
        colaborator_obj = self.get_object()
        food_request_limit_obj = models.FoodRequestLimit.objects.get(
            colaborator=colaborator_obj
        )
        food_request_limit_rep = self.get_serializer(food_request_limit_obj)
        return Response(food_request_limit_rep.data)


    @action(detail=False, methods=['GET'])
    def open_door(self, request, pk=None):
        user_obj = request.user
        # Validar si el user_obj es superusuario
        try:
            if user_obj.is_superuser:
                # Leer id del colaborador desde query_params
                colaborator_id = request.query_params.get('colaborator_id')
                colaborator_obj = self.get_queryset().get(pk=colaborator_id)

            else:
                colaborator_obj = self.get_queryset().get(user=user_obj)

            door_id = request.query_params.get('door_id')
            door_obj = colaborator_obj.doors.get(pk=door_id)

            utils_colabotator.open_door(colaborator_obj, door_obj)
            return Response({}, status=status.HTTP_200_OK)

        except (models.Colaborator.DoesNotExist, models.Door.DoesNotExist):
            return Response({}, status=status.HTTP_403_FORBIDDEN)
        

    # Listar las puertas a las que tiene acceso el colaborador
    @action(detail=False, methods=['GET'])
    def doors(self, request, pk=None):
        user_obj = request.user
        # Validar si el user_obj es superusuario
        try:
            if user_obj.is_superuser:
                # Leer id del colaborador desde query_params
                colaborator_id = request.query_params.get('colaborator_id')
                colaborator_obj = self.get_queryset().get(pk=colaborator_id)

            else:
                colaborator_obj = self.get_queryset().get(user=user_obj)

            doors = colaborator_obj.doors.all()
            serializer = serializers.Door(doors, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except models.Colaborator.DoesNotExist:
            return Response({}, status=status.HTTP_403_FORBIDDEN)
