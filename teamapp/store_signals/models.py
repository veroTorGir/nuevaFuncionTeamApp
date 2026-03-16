from store import models
from django.db.models.signals import post_delete, pre_save, post_save, pre_delete
from django.dispatch import receiver


@receiver(pre_save, sender=models.Stock)
def stock_update(sender, **kwargs):
    stock_obj = kwargs['instance']

    if stock_obj.update and stock_obj.id:
        models.StockUpdate.objects.create(
            stock=stock_obj,
            quantity=stock_obj.quantity,
            cost=stock_obj.cost,
            value=stock_obj.value
        )
        stock_obj.update = False
