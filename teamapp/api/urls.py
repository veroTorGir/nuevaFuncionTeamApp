from django.urls import include, path
from rest_framework import routers
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView
)
from .views import CompanyViewSet, CityViewSet


router = routers.DefaultRouter()
router.register(r'companies', CompanyViewSet)
router.register(r'cities', CityViewSet, basename='city')

urlpatterns = [
    path('accounts/', include('api.authentication.urls')),
    path('admin_store/', include('api.admin_store.urls')),
    path('colaborator/', include('api.colaborator.urls')),
    path('restaurant/', include('api.restaurant.urls')),
    path('store/', include('api.store.urls')),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify')
]

urlpatterns += router.urls