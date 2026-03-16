import logging
from api.admin_store import serializers as api_admin_store_serializers, pagination as api_admin_store_pagination
from dashboard import models, serializers
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets, status
from rest_framework.authentication import BasicAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from store import models as store_models

logger = logging.getLogger(__name__)


class Colaborator(viewsets.ReadOnlyModelViewSet):
    authentication_classes = (BasicAuthentication, JWTAuthentication)
    pagination_class = api_admin_store_pagination.StandardResultsSetPagination
    permission_classes = (IsAuthenticated, IsAdminUser)
    queryset = models.Colaborator.objects.filter(
        user__is_active=True
    )
    serializer_class = api_admin_store_serializers.Colaborator
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['discord_id', 'position__area_fk', 'rooms']
    search_fields = ['user__first_name', 'user__last_name', 'document_number']


    @action(detail=True, methods=['GET'])
    def balance(self, request, pk=None):
        colaborator = self.get_object()
        balance_obj = store_models.Balance.objects.get(colaborator=colaborator)
        serializer = serializers.Balance(balance_obj)
        return Response(serializer.data, status=status.HTTP_200_OK)


    @action(
        detail=False,
        methods=['POST'],
        serializer_class=api_admin_store_serializers.UWattEvent)
    def complete_uwatt_event_processing(self, request):
        """
        API para completar un evento de UWatt cuando el colaborador no tenía una billetera asignada
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


    @action(detail=True, methods=['POST'], serializer_class=serializers.ColaboratorScheduleUploadExcel)
    def set_schedule(self, request, pk=None):
        colaborator_obj = self.get_object()
        serializer = self.get_serializer(
            data=request.data,
            context={
                'colaborator_obj': colaborator_obj
            }
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    

    @action(detail=True, methods=['POST'], serializer_class=api_admin_store_serializers.ColaboratorSetPubliKey)
    def set_public_key(self, request, pk=None):
        colaborator_obj = self.get_object()
        serializer = self.get_serializer(
            colaborator_obj,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
