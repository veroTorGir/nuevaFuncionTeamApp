import pytz
from api.restaurant import serializers, pagination
from api.utils import google, reporte_comidas
from dashboard import models as dashboard_models
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from rest_framework.authentication import BasicAuthentication, SessionAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import viewsets, status, views
from rest_framework_simplejwt.authentication import JWTAuthentication
from restaurant import models as restaurant_models


class Report(viewsets.ReadOnlyModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated,)
    queryset = restaurant_models.Report.objects.all()
    serializer_class = serializers.Report

    def get_serializer(self, *args, **kwargs):
        # Add request to context to assign the user to the report
        context = kwargs.pop('context', {})
        context['request'] = self.request
        return super().get_serializer(*args, context=context, **kwargs)


    @action(detail=False, methods=['GET', 'POST'])
    def generate(self, request, *args, **kwargs):
        # GET: Obtener client_email de para poder compartir la hoja de donde se quiere ver la vista previa        
        if request.method == 'GET':
            client_email = google.get_spread_sheet_client_email()
            context = {
                'client_email': client_email
            }
            return Response(context)
        
        # POST: Generar reporte
        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)
    

class FoodCaller(viewsets.ModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated, IsAdminUser)
    queryset = restaurant_models.FoodCaller.objects.all()
    serializer_class = serializers.FoodCaller

    def get_serializer(self, *args, **kwargs):
        context = kwargs.pop('context', {})
        context['user'] = self.request.user
        return super().get_serializer(*args, context=context, **kwargs)
    

class FoodTransfer(viewsets.GenericViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated,)
    queryset = restaurant_models.FoodTransfer.objects.all()
    pagination_class = pagination.StandardResultsSetPagination

    def _get_today(self):
        tz = pytz.timezone('America/Bogota')
        return timezone.now().astimezone(tz)

    def _get_colaborator(self, request):
        """Si el usuario es admin y envía colaborator_id, actúa en nombre de ese colaborador.
        Si es un colaborador normal, usa su propio perfil."""
        user = request.user
        colaborator_id = request.data.get('colaborator_id') or request.query_params.get('colaborator_id')

        if colaborator_id and (user.is_superuser or user.is_staff):
            return dashboard_models.Colaborator.objects.get(pk=colaborator_id)

        return user.colaborator

    @action(detail=False, methods=['POST'], serializer_class=serializers.FoodTransferCreate)
    def transfer(self, request):
        colaborator = self._get_colaborator(request)
        today = self._get_today()
        serializer = serializers.FoodTransferCreate(
            data=request.data,
            context={'colaborator': colaborator, 'today': today}
        )
        serializer.is_valid(raise_exception=True)
        food_transfer = serializer.save()
        return Response(
            serializers.FoodTransferList(food_transfer).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['POST'], serializer_class=serializers.FoodVacate)
    def vacate(self, request):
        colaborator = self._get_colaborator(request)
        today = self._get_today()
        serializer = serializers.FoodVacate(
            data=request.data,
            context={'colaborator': colaborator, 'today': today}
        )
        serializer.is_valid(raise_exception=True)
        food_transfer = serializer.save()
        return Response(
            serializers.FoodTransferList(food_transfer).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['GET'], serializer_class=serializers.FoodTransferList)
    def vacant(self, request):
        today = self._get_today().date()
        vacant_transfers = restaurant_models.FoodTransfer.objects.filter(
            date=today,
            status=restaurant_models.FoodTransfer.Status.VACANT,
        )
        serializer = serializers.FoodTransferList(vacant_transfers, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['POST'], serializer_class=serializers.FoodClaim)
    def claim(self, request, pk=None):
        food_transfer = self.get_object()
        colaborator = self._get_colaborator(request)
        today = self._get_today()
        serializer = serializers.FoodClaim(
            data={},
            context={
                'colaborator': colaborator,
                'today': today,
                'food_transfer': food_transfer,
            }
        )
        serializer.is_valid(raise_exception=True)
        food_transfer = serializer.save()
        return Response(
            serializers.FoodTransferList(food_transfer).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['POST'], serializer_class=serializers.FoodTransferAccept)
    def accept(self, request, pk=None):
        food_transfer = self.get_object()
        colaborator = self._get_colaborator(request)
        today = self._get_today()
        serializer = serializers.FoodTransferAccept(
            data={},
            context={
                'colaborator': colaborator,
                'today': today,
                'food_transfer': food_transfer,
            }
        )
        serializer.is_valid(raise_exception=True)
        food_transfer = serializer.save()
        return Response(
            serializers.FoodTransferList(food_transfer).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['POST'], serializer_class=serializers.FoodTransferReject)
    def reject(self, request, pk=None):
        food_transfer = self.get_object()
        colaborator = self._get_colaborator(request)
        today = self._get_today()
        serializer = serializers.FoodTransferReject(
            data={},
            context={
                'colaborator': colaborator,
                'today': today,
                'food_transfer': food_transfer,
            }
        )
        serializer.is_valid(raise_exception=True)
        food_transfer = serializer.save()
        return Response(
            serializers.FoodTransferList(food_transfer).data,
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['GET'], serializer_class=serializers.FoodTransferList)
    def pending(self, request):
        colaborator = self._get_colaborator(request)
        today = self._get_today().date()
        pending_transfers = restaurant_models.FoodTransfer.objects.filter(
            to_colaborator=colaborator,
            date=today,
            status=restaurant_models.FoodTransfer.Status.PENDING,
        )
        serializer = serializers.FoodTransferList(pending_transfers, many=True)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='food_type',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description='Tipo de comida a transferir',
                enum=[choice[0] for choice in restaurant_models.FoodTransfer.FoodType.choices]
            )
        ],
        responses={
            200: serializers.EligibleRecipient(many=True),
            400: OpenApiTypes.OBJECT
        }
    )
    @action(detail=False, methods=['GET'], serializer_class=serializers.EligibleRecipientRequest)
    def eligible_recipients(self, request):
        """Retorna la lista de colaboradores a los que se puede transferir una comida.
        Parámetros: food_type (requerido)"""
        colaborator = request.user.colaborator
        today = self._get_today()

        # Validar usando el serializador
        serializer_in = self.get_serializer(
            data={'food_type': request.query_params.get('food_type')},
            context={'colaborator': colaborator, 'today': today}
        )
        serializer_in.is_valid(raise_exception=True)

        # Obtener colaboradores elegibles
        eligible = serializer_in.get_eligible_recipients()

        # Paginar la respuesta
        page = self.paginate_queryset(eligible)
        serializer_out = serializers.EligibleRecipient(page, many=True)
        return self.get_paginated_response(serializer_out.data)

    @action(detail=False, methods=['POST'],
            serializer_class=serializers.FoodConfirm,
            permission_classes=[IsAuthenticated, IsAdminUser])
    def confirm(self, request):
        """Confirmar que un colaborador recibió su comida en el restaurante.
        Una vez confirmada, la comida no puede ser transferida ni dejada vacante."""
        today = self._get_today()
        serializer = serializers.FoodConfirm(
            data=request.data,
            context={'today': today}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Comida confirmada'}, status=status.HTTP_200_OK)


class AccumulatedFoodAccount(views.APIView):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    permission_classes = (IsAuthenticated, IsAdminUser)

    def get(self, request):
        serializer_in = serializers.AccumulatedFoodAccount(data=request.query_params)
        serializer_in.is_valid(raise_exception=True)

        context = reporte_comidas.accumulated_food_account(serializer_in.data.get('date'))
        return Response(context)