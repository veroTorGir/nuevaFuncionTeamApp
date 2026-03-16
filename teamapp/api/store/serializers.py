from store import models
from rest_framework import serializers


class Collection(serializers.ModelSerializer):
    class Meta:
        model = models.Collection
        fields = '__all__'


class Coupon(serializers.ModelSerializer):
    class Product(serializers.ModelSerializer):
        class Meta:
            model = models.Product
            fields = ['id','name']

    product = Product(many=True)
    class Meta:
        model = models.Coupon
        fields = '__all__'


class ProductType(serializers.ModelSerializer):
    class Meta:
        model = models.ProductType
        fields = '__all__'


class Stock(serializers.ModelSerializer):
    class Product(serializers.ModelSerializer):
        class Meta:
            model = models.Product
            fields = '__all__'

        class ProductMetadata(serializers.ModelSerializer):
            class Meta:
                model = models.ProductMetadata
                fields = ['product_type', 'collection']
                depth = 1

        metadata = ProductMetadata()


        class ProductVariant(serializers.ModelSerializer):
            class Meta:
                model = models.ProductVariant
                fields = ['id', 'name', 'image', 'sizes']
                depth = 1

        variants = ProductVariant(many=True)

    product = Product()
    class Meta:
        model = models.Stock
        fields = '__all__'


class StockHistory(serializers.ModelSerializer):
    class Meta:
        model = models.StockHistory
        exclude = ['balance_transaction', 'cost']
        depth = 1


class StockPurchase(serializers.Serializer):
    quantity = serializers.IntegerField()

    def validate(self, attrs):
        user = self.context['request'].user
        balance_obj = models.Balance.objects.get(colaborator__user=user)
        stock = self.context['stock']

        purchase_value = stock.value * attrs['quantity']

        if balance_obj.value < purchase_value:
            error = {'quantity': 'Saldo insufuciente'}
            raise serializers.ValidationError(error)

        return super().validate(attrs)


class StockTrustPurchase(serializers.Serializer):
    class StockQuantity(serializers.Serializer):
        id = serializers.IntegerField()
        quantity = serializers.IntegerField(min_value=1)
        variant_id = serializers.IntegerField(required=False)
        size_id = serializers.IntegerField(required=False)


    user = serializers.IntegerField()
    stock_quantity = StockQuantity(many=True, required=True, allow_empty=False)
    coupon_code = serializers.CharField(required=False, allow_blank=False)

    def validate_stock_quantity(self, values):
        stock_ids = [sq['id'] for sq in values]
        
        # Obtener todos los objetos de stock de una vez para evitar múltiples queries
        stock_query = models.Stock.objects.filter(pk__in=stock_ids)
        if not stock_query:
            raise serializers.ValidationError({
                'stock_quantity': {
                    'non_field_errors': ['No se encontraron los productos']
                }
            })

        # Verificar que todos los stocks sean de la misma tienda usando el ORM
        store_ids = stock_query.values_list('store_id', flat=True).distinct()
        if store_ids.count() > 1:
            raise serializers.ValidationError({
                'stock_quantity': {
                    'store_id': ['Todos los productos deben ser de la misma tienda']
                }
            })

        for value in values:
            # Validar que los objetos no se repitan por id
            if value.get('variant_id', None) is None:
                if stock_ids.count(value['id']) > 1:
                    error = {'stock_quantity': ['Los objetos no pueden repetirse por id']}
                    raise serializers.ValidationError(error)
            # Si es posible que se repita el ID, pero validamos que stock concuerde con su variant
            else:
                if not models.Stock.objects.filter(
                    pk=value['id'],
                    product__variants__pk=value['variant_id'],
                    product__variants__sizes__pk=value['size_id']
                ).exists():
                    error = {'stock_quantity': ['El stock no concuerda con su variant']}
                    raise serializers.ValidationError(error)
                
        return values

    def validate(self, attrs):
        try:
            balance_obj = models.Balance.objects.get(colaborator__user=attrs['user'])
        except models.Balance.DoesNotExist:
            error = {'user': ['Usuario no encontrado']}
            raise serializers.ValidationError(error)

        coupon_code = attrs.get('coupon_code', None)
        if coupon_code is not None:
            try:
                coupon = models.Coupon.objects.get(code=coupon_code)
                coupon_is_valid = coupon.is_valid()
                if not coupon_is_valid:
                    error = {'coupon_code': 'Cupón expirado'}
                    raise serializers.ValidationError(error)
                attrs['coupon'] = coupon
            except models.Coupon.DoesNotExist:
                error = {'coupon_code': 'Cupón no encontrado'}
                raise serializers.ValidationError(error)

        return super().validate(attrs)


class Store(serializers.ModelSerializer):
    class Meta:
        model = models.Store
        fields = '__all__'


class BalanceTransaction(serializers.ModelSerializer):
    class Meta:
        model = models.BalanceTransaction
        exclude = ['balance']