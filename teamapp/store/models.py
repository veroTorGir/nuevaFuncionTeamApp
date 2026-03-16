from django.db import models
from django.contrib import auth
from django.conf import settings
from django.utils import timezone



class Balance(models.Model):
    user = models.OneToOneField(auth.models.User, models.SET_NULL, null=True)
    colaborator = models.OneToOneField('dashboard.Colaborator', models.SET_NULL, null=True)
    last_updated = models.DateTimeField(auto_now=True)
    value = models.IntegerField(default=0)

    def __str__(self) -> str:
        if self.colaborator:
            return f"{self.colaborator.user.get_full_name()} | {self.value/100}"
        
        return super().__str__()


class BalanceTransaction(models.Model):
    TP_RECHARGE = '1'
    TP_RETIREMENT = '2'
    TP_BUY = '3'
    TP = [
        (TP_RECHARGE, 'Recarga'),
        (TP_RETIREMENT, 'Retiro'),
        (TP_BUY, 'Compra')
    ]
    transaction_hash = models.CharField(
        max_length=66,
        null=True,
        blank=True,
        help_text="Hash de la transacción si fue hecha con uWatts"
    )
    balance = models.ForeignKey(Balance, models.CASCADE)
    type = models.CharField(max_length=3, choices=TP)
    value = models.IntegerField()

    coupon = models.ForeignKey('Coupon', models.SET_NULL, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.balance.colaborator.user.get_full_name()} | {self.value/100:,.2f}"

class Collection(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self) -> str:
        return self.name

class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    discount_percentage = models.IntegerField(help_text="Discount percentage (0-100)")
    product = models.ManyToManyField('Product', related_name='coupons')
    expires_at = models.DateTimeField()
    active = models.BooleanField(default=True)

    only_one_use = models.BooleanField(default=False)
    used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.code} ({self.discount_percentage}% off, expires: {self.expires_at.strftime('%Y-%m-%d')})"
    
    def is_valid(self, product_obj: 'Product' = None):
        """Check if the coupon is still valid (not expired)"""
        if not self.active:
            return False
        time_condition = timezone.now() <= self.expires_at
        if not time_condition:
            self.active = False
            self.save()
        if not product_obj:
            return time_condition
        return time_condition and product_obj in self.product.all()
    
    def change_to_used(self):
        if self.only_one_use:
            self.used = True
            self.used_at = timezone.now()
            self.active = False
            self.save()
        return True

class Product(models.Model):
    name = models.CharField(max_length=70)
    last_updated = models.DateTimeField(auto_now=True)
    description = models.TextField(null=True, blank=True)
    picture = models.ImageField(upload_to='store', null=True)

    def __str__(self) -> str:
        return f"({self.pk}) {self.name}"

class ProductMetadata(models.Model):
    product = models.OneToOneField(Product, models.CASCADE, related_name='metadata')
    product_type = models.ForeignKey('ProductType', on_delete=models.SET_NULL, null=True, blank=True)
    collection = models.ForeignKey(Collection, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self) -> str:
        return f"({self.product.pk})"

class ProductVariant(models.Model):
    name = models.CharField(max_length=70)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    sizes = models.ManyToManyField('Size', null=True, blank=True)
    image = models.ImageField(upload_to='store', null=True)

    def __str__(self) -> str:
        return f"({self.product.pk}): {self.name}"


class ProductType(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Size(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Stock(models.Model):
    store = models.ForeignKey('Store', models.CASCADE)
    product = models.ForeignKey(Product, models.CASCADE)
    last_updated = models.DateTimeField(auto_now=True)
    update = models.BooleanField(default=False) # Marcar en verdadero cuando se vaya a actualizar el stock
    active = models.BooleanField(default=True)
    quantity = models.IntegerField()
    cost = models.IntegerField()
    value = models.IntegerField()

    def __str__(self) -> str:
        return f"({self.product.pk}) {self.product.name}: C: ${self.cost/100}, V: ${self.value/100}"
    
    class Meta:
        unique_together = ['store', 'product']


class StockUpdate(models.Model):
    stock = models.ForeignKey(Stock, models.SET_NULL, null=True)
    last_updated = models.DateTimeField(auto_now=True)
    quantity = models.IntegerField()
    cost = models.IntegerField()
    value = models.IntegerField()


class StockHistory(models.Model):
    date_time = models.DateTimeField(auto_now_add=True)
    store = models.ForeignKey('Store', models.CASCADE)
    product = models.ForeignKey(Product, models.CASCADE)
    quantity = models.IntegerField()
    cost = models.IntegerField()
    value = models.IntegerField()
    balance_transaction = models.ForeignKey(BalanceTransaction, models.SET_NULL, null=True)
    product_variant = models.ForeignKey(ProductVariant, models.SET_NULL, null=True)
    size = models.ForeignKey(Size, models.SET_NULL, null=True)


class Store(models.Model):
    name = models.CharField(max_length=70)
    is_active = models.BooleanField(
        default=True,
        help_text="Indica si la tienda está activa y puede ser usada para compras"
    )
    last_updated = models.DateTimeField(auto_now=True)
    description = models.TextField(null=True, blank=True)
    picture = models.ImageField(upload_to='store', null=True)

    def __str__(self) -> str:
        return f"({self.pk}) {self.name}"


class UWattEvent(models.Model):
    webhook_id = models.CharField(max_length=19)
    event_id = models.CharField(max_length=22, unique=True)
    event_created_at = models.DateTimeField()
    type = models.CharField(max_length=100)
    event = models.JSONField()
    proccessed = models.BooleanField(
        default=False,
        help_text="Indica si el evento ya fue procesado y se creo una BalanceTransaction"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    
    def set_proccessed(self, value: bool):
        self.proccessed = value
        self.save()
        return self.proccessed
