import dateparser
from api.store import serializers, pagination
from api.utils import colaborator as utils_colabotator
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import filters, viewsets
from rest_framework_simplejwt.authentication import JWTAuthentication
from store import models, utils



class BalanaceTransaction(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = models.BalanceTransaction.objects.all()
    serializer_class = serializers.BalanceTransaction
    pagination_class = pagination.StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['balance', 'type']

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return self.queryset
        return self.queryset.filter(balance__colaborator__user=user)
    

class Collection(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = models.Collection.objects.all()
    serializer_class = serializers.Collection

class Coupon(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = models.Coupon.objects.filter(active=True)
    serializer_class = serializers.Coupon

    def get_queryset(self):
        queryset = super().get_queryset()
        code = self.request.query_params.get('code', None)
        if code:
            queryset = queryset.filter(code=code)
        else:
            queryset = models.Coupon.objects.none()
        return queryset

class ProductType(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = models.ProductType.objects.all()
    serializer_class = serializers.ProductType

class Stock(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = models.Stock.objects.filter(
        active=True,
        quantity__gt=0
    )
    serializer_class = serializers.Stock
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['store']
    search_fields = ['store__name']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        has_variants = self.request.query_params.get('has_variants', 'false')
        
        if has_variants is not None:
            has_variants = has_variants.lower() == 'true'
            if has_variants:
                # Filter products that have variants
                queryset = queryset.filter(product__variants__isnull=False).distinct()
            else:
                # Filter products that don't have variants
                queryset = queryset.exclude(product__variants__isnull=False)
                
        return queryset

    @action(
        detail=True,
        methods=['POST'],
        serializer_class=serializers.StockPurchase
    )
    def purchase(self, request, pk=None):
        stock = self.get_object()
        serializer = self.serializer_class(data=request.data, context={'request': request, 'stock': stock})
        
        if serializer.is_valid():
            # DO PURCHASE
            balance_obj = models.Balance.objects.get(colaborator__user=request.user)
            stock.quantity -= serializer.data['quantity']
            
            balance_transaction = models.BalanceTransaction.objects.create(
                balance=balance_obj,
                type=models.BalanceTransaction.TP_BUY,
                value=stock.value
            )

            stock_history = models.StockHistory.objects.create(
                date_time=dateparser.parse('now'),
                store=stock.store,
                product=stock.product,
                quantity=serializer.data['quantity'],
                cost=stock.cost,
                value=stock.value,
                balance_transaction=balance_transaction
            )

            balance_obj.value -= stock.value
            balance_obj.save()
            stock.save()

            serializer_out = serializers.BalanceTransaction(balance_transaction)

            return Response(serializer_out.data)

        return Response(serializer.errors, status=400)


    @action(
        detail=False,
        methods=['POST'],
        serializer_class=serializers.StockTrustPurchase,
    )
    def trust_purchase(self, request, pk=None):
        data_in = request.data
        # Fix temporal para controlar seguir permitiendo compras con cuenta de admin a través de este endpoint
        is_staff = request.user.is_staff
        has_admin_group = request.user.groups.filter(name='admin').exists()
        is_superuser = request.user.is_superuser
        if not is_staff or not has_admin_group or not is_superuser or not data_in.get('user', None):
            data_in['user'] = request.user.pk

        # Validar datos de entrada
        serializer = self.serializer_class(
            data=data_in,
            context={'request': request}
        )

        if serializer.is_valid():
            user = serializer.data['user']
            stock_quantity = serializer.data['stock_quantity']
            coupon_obj = serializer.validated_data.get('coupon', None)

            # atomic transaction with SELECT FOR UPDATE to prevent race conditions
            with transaction.atomic():
                # Lock the balance object first to prevent concurrent modifications
                balance_obj = models.Balance.objects.select_for_update().get(colaborator__user=user)
                
                if coupon_obj and coupon_obj.is_valid():
                    coupon_obj = models.Coupon.objects.select_for_update().get(id=coupon_obj.id)

                stock_update = []
                stock_history_create = []
                total_purchase_value = 0
                
                # First, lock all stock objects that will be modified
                stock_ids = [sq['id'] for sq in stock_quantity]
                stock_objects = {}
                
                # Get all stock objects with locks to prevent race conditions
                for stock in models.Stock.objects.select_for_update().filter(pk__in=stock_ids, active=True):
                    stock_objects[stock.pk] = stock
                
                # Validate all stocks exist and have sufficient quantity
                applied_discount = 0

                for sq in stock_quantity:
                    stock_id = sq['id']
                    quantity = sq['quantity']
                    
                    if stock_id not in stock_objects:
                        return Response({'error': [f'Stock {stock_id} not found or not active']}, status=400)

                    stock_obj = stock_objects[stock_id]
                    
                    # Check if there's enough quantity
                    if not stock_obj.product.variants.exists() and stock_obj.quantity < quantity:
                        return Response({'error': [f'Insufficient quantity for stock {stock_id}']}, status=400)
                    
                    total_purchase_value += stock_obj.value * quantity

                    if coupon_obj and coupon_obj.is_valid(stock_obj.product):
                        discount = stock_obj.value * quantity * (coupon_obj.discount_percentage / 100)
                        total_purchase_value -= discount
                        applied_discount += discount
                        
                # Check if user has enough balance
                if balance_obj.value < total_purchase_value:
                    return Response({'error': [f'You have only ${balance_obj.value} and need ${total_purchase_value}']}, status=400)

                # Create the transaction object
                bt_data = {
                    'balance': balance_obj,
                    'type': models.BalanceTransaction.TP_BUY,
                    'value': total_purchase_value
                }
                if coupon_obj:
                    bt_data['coupon'] = coupon_obj
                balance_transaction_obj = models.BalanceTransaction.objects.create(**bt_data)
                
                # Now process each stock item
                for sq in stock_quantity:
                    quantity = sq['quantity']
                    variant_id = sq.get('variant_id', None)
                    size_id = sq.get('size_id', None)
                    stock_obj = stock_objects[sq['id']]

                    # For now, products with variants dont change their stock quantity 
                    # because they're being buy under demand
                    if not stock_obj.product.variants.exists():
                        stock_obj.quantity -= quantity

                    if stock_obj.quantity == 0:
                        stock_obj.active = False
                    
                    extra_fields = {}
                    if variant_id and size_id:
                        extra_fields['product_variant'] = models.ProductVariant.objects.get(pk=variant_id)
                        extra_fields['size'] = models.Size.objects.get(pk=size_id)

                    stock_history_obj = models.StockHistory(
                        store=stock_obj.store,
                        product=stock_obj.product,
                        quantity=quantity,
                        cost=stock_obj.cost,
                        value=stock_obj.value,
                        balance_transaction=balance_transaction_obj,
                        **extra_fields
                    )

                    stock_history_create.append(stock_history_obj)
                    stock_update.append(stock_obj)

                # Update the balance
                balance_obj.value -= total_purchase_value
                
                # Perform all database updates
                models.Stock.objects.bulk_update(stock_update, ['quantity', 'active'])
                models.StockHistory.objects.bulk_create(stock_history_create)
                balance_obj.save()

                if coupon_obj:
                    coupon_obj.change_to_used()
                
            
            # Prepare notification message with discount info if applicable
            notification_message = f'<@{balance_obj.colaborator.discord_id}> después de su compra tiene ${balance_obj.value/100}'
            utils.discord_notification(notification_message)

            # Get Colaborator and Store objects
            colaborator_obj = balance_obj.colaborator
            store_obj = stock_update[0].store  # Assuming all stocks are from the same from serializer validated data
            
            # TODO: Open the store door
            # NOTE: Door related to Store does not exist yet
            # utils_colabotator.open_door(colaborator_obj, store_obj.door)

            message = f'Compra exitosa para {colaborator_obj.user.username}'
            if coupon_obj:
                message += f' con descuento del {coupon_obj.discount_percentage}% usando el codigo {coupon_obj.code}'

            return Response({'msg': message})
        
        return Response(serializer.errors, status=400)


    @action(
        detail=False,
        methods=['GET'],
        serializer_class=serializers.StockHistory,
        pagination_class=pagination.StandardResultsSetPagination
    )
    def history(self, request):
        user_obj = request.user
        store_id = request.query_params.get('store', None)
        if store_id:
            stock_history_query = models.StockHistory.objects.filter(
                store__id=store_id,
                balance_transaction__balance__colaborator__user=user_obj
            )
        else:
            stock_history_query = models.StockHistory.objects.filter(
                balance_transaction__balance__colaborator__user=user_obj
            )
        
        page = self.paginate_queryset(stock_history_query)
        if page:
            serializer = self.serializer_class(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.serializer_class(stock_history_query, many=True)
        return Response(serializer.data)


class Store(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    queryset = models.Store.objects.filter(is_active=True).order_by('name')
    serializer_class = serializers.Store
    pagination_class = pagination.StandardResultsSetPagination
    # filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    # filterset_fields = ['balance']
    # search_fields = ['name']