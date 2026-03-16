from api.restaurant import views
from django.urls import include, path
from rest_framework import routers


router = routers.DefaultRouter()
router.register('report', views.Report)
router.register('food_caller', views.FoodCaller)
router.register('food_transfer', views.FoodTransfer)

urlpatterns = [
    path('accumulated_food_account/', views.AccumulatedFoodAccount.as_view())
]

urlpatterns += router.urls