from api.admin_store import views
from django.urls import include, path
from rest_framework import routers


router = routers.DefaultRouter()
router.register('colaborator', views.Colaborator)

urlpatterns = [
]

urlpatterns += router.urls