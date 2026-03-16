from django.contrib import admin
from . import models


@admin.register(models.Balance)
class Balance(admin.ModelAdmin):
    list_display = ['colaborator', 'last_updated', 'value']
    search_fields = [
        'colaborator__user__username',
        'colaborator__user__first_name',
        'colaborator__user__last_name',
        'colaborator__user__email',
        'colaborator__public_key',
        'colaborator__document_number',
        'colaborator__discord_id'
    ]
    raw_id_fields = ['colaborator', 'user']
    

@admin.register(models.BalanceTransaction)
class BalanceTransaction(admin.ModelAdmin):
    list_display = [
        'id',
        'balance',
        'type',
        'value',
        'transaction_hash',
        'created_at',
        'updated_at',
    ]
    search_fields = [
        'balance__colaborator__user__username',
        'balance__colaborator__user__first_name',
        'balance__colaborator__user__last_name',
        'balance__colaborator__user__email',
        'balance__colaborator__public_key',
        'balance__colaborator__document_number',
        'balance__colaborator__discord_id'
    ]

@admin.register(models.Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']

class ProductMetadataInline(admin.TabularInline):
    model = models.ProductMetadata
    extra = 0
    raw_id_fields = ['product_type', 'collection']
    fields = ['product_type', 'collection']
    verbose_name = 'Metadata'
    verbose_name_plural = 'Metadata'
    can_delete = False
    show_change_link = True



@admin.register(models.Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percentage', 'expires_at', 'active']
    search_fields = ['code']

@admin.register(models.Product)
class Product(admin.ModelAdmin):
    list_display = [
        'id',
        'product_type',
        'collection',
        'name',
        'description',
        'picture'
    ]
    search_fields = ['name']
    inlines = [ProductMetadataInline]
    list_filter = ['metadata__product_type', 'metadata__collection']

    # Display
    def product_type(self, obj):
        return obj.metadata.product_type if obj.metadata else None
    product_type.short_description = 'Product Type'

    def collection(self, obj):
        return obj.metadata.collection if obj.metadata else None
    collection.short_description = 'Collection'


@admin.register(models.ProductMetadata)
class ProductMetadataAdmin(admin.ModelAdmin):
    list_display = ['product', 'product_type', 'collection']
    list_filter = ['product_type', 'collection']
    raw_id_fields = ['product', 'product_type', 'collection']
    search_fields = ['product__name']

@admin.register(models.ProductType)
class ProductTypeAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(models.ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'name', 'product']
    search_fields = [
        'name',
        'product__name',
    ]
    list_select_related = ['product']
    filter_horizontal = ['sizes']
    raw_id_fields = ['product']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'product', 'sizes', 'image')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'product'
        )
    
    def save_model(self, request, obj, form, change):
        # Aquí puedes agregar validaciones personalizadas antes de guardar
        super().save_model(request, obj, form, change)

@admin.register(models.Size)
class SizeAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']

@admin.register(models.Stock)
class Stock(admin.ModelAdmin):
    list_display = [
        'store',
        'product',
        'product__name',
        'last_updated',
        'update',
        'active',
        'quantity',
        'cost',
        'value'
    ]
    list_filter = ['store', 'product', 'update', 'active']
    list_editable = ['update', 'active']
    raw_id_fields = ['store', 'product']
    search_fields = ['product__name']

    def product__name(self, obj):
       return obj.product.name


@admin.register(models.StockUpdate)
class StockUpdate(admin.ModelAdmin):
    list_display = [
        'stock',
        'last_updated',
        'quantity',
        'value',
        'cost',
    ]


@admin.register(models.StockHistory)
class StockHistory(admin.ModelAdmin):
    list_display = [
        'date_time',
        'store',
        'product',
        'product_variant',
        'size',
        'quantity',
        'value',
        'cost',
        'balance_transaction'
    ]
    list_filter = ['store', 'product']
    search_fields = [
        'product__name',
        'balance_transaction__balance__colaborator__user__username',
        'balance_transaction__balance__colaborator__user__first_name',
        'balance_transaction__balance__colaborator__user__last_name',
        'balance_transaction__balance__colaborator__user__email',
        'balance_transaction__balance__colaborator__public_key',
        'balance_transaction__balance__colaborator__document_number',
        'balance_transaction__balance__colaborator__discord_id'
    ]
    raw_id_fields = ['store', 'product', 'product_variant', 'balance_transaction']


@admin.register(models.Store)
class Store(admin.ModelAdmin):
    list_display = [
        'name',
        'description',
        'picture',
        'is_active',
    ]
    search_fields = ['name']
    list_filter = ['is_active']


@admin.register(models.UWattEvent)
class UWattEvent(admin.ModelAdmin):
    list_display = [
        "id",
        "webhook_id",
        "event_id",
        "event_created_at",
        "type",
        "proccessed",
        "created_at",
        "updated_at",
    ]
