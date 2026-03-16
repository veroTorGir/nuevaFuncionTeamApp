from api.colaborator import views
from django.urls import include, path
from rest_framework import routers


router = routers.DefaultRouter()
router.register('', views.Colaborator)

urlpatterns = [
]

urlpatterns += router.urls