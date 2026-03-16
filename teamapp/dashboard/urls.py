from django.urls import include, path
from rest_framework import routers
from . import views


router = routers.DefaultRouter()
router.register('area', views.Area)
router.register('colaborator', views.Colaborator)
router.register('task', views.Task)
router.register('schedule', views.Schedule)

urlpatterns = [
    path('admin/', views.index_admin, name="dashboard_index_admin"),
    path('reset-password/<str:uidb64>/<str:token>/', views.reset_password, name="password_reset_confirm"),
    path('new_schedule/', views.DownloadSchedule.as_view(), name="download_schedule"),
]

urlpatterns += router.urls