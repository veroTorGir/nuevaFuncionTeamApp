from django.urls import include, path
from rest_framework import routers
from . import views


router = routers.DefaultRouter()

urlpatterns = [
    path('', views.index, name="store_index"),
]

urlpatterns += router.urls