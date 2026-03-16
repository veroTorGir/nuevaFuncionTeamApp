from dashboard.models import Company, Place
from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from .serializers import CompanySerializer, PlaceSerializer


class CompanyViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """
    A viewset that provides read-only `list` action.
    """
    queryset = Company.objects.all()
    serializer_class = CompanySerializer


class CityViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """
    API endpoint that allows listing cities (Place model).
    """
    permission_classes = [IsAuthenticated]
    queryset = Place.objects.select_related('department__country').all()
    serializer_class = PlaceSerializer
