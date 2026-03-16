from django.urls import include, path
from rest_framework import routers
from . import views


router = routers.DefaultRouter()
router.register('balance_transaction', views.BalanaceTransaction)
router.register('collection', views.Collection)
router.register('coupon', views.Coupon)
router.register('product_type', views.ProductType)
router.register('stock', views.Stock)
router.register('', views.Store)

urlpatterns = [
]

urlpatterns += router.urls