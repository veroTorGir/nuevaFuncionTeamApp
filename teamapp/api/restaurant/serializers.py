import json
from api.utils import discord
from api.utils import google, reporte_comidas
from dashboard import models as dashboard_models
from dashboard import utils as dashboard_utils
from restaurant import models as restaurant_models
from restaurant.utils import food_request_limit
from rest_framework import serializers, status


class Report(serializers.ModelSerializer):
    admin = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = restaurant_models.Report
        fields = [
            'output_type',
            'date_from',
            'date_to',
            'google_response',
            'spread_sheet_url_shared',
            'dataframe_json',
            'company',
            'admin'
        ]
        read_only_fields = ['dataframe_json', 'google_response']

    def validate(self, attrs):
        if attrs['output_type'] == restaurant_models.Report.OutputType.GSHEET:
            if 'spread_sheet_url_shared' not in attrs or not attrs['spread_sheet_url_shared']:
                errors = {
                    'spread_sheet_url_shared': ['It is necessary to generate the report in a Google Sheet']
                }
                raise serializers.ValidationError(errors)
        return super().validate(attrs)

    def create(self, validated_data):
        company_obj = validated_data['company']

        if validated_data['output_type'] == restaurant_models.Report.OutputType.GSHEET:
            # Generar reporte
            df = reporte_comidas.generate_df(
                validated_data['date_from'],
                validated_data['date_to'],
                company_obj
            )
            # Prepare df object like a json to save in DB
            validated_data['dataframe_json'] = json.loads(df.to_json())

            # Publish food report to google spreadsheet
            google_response = google.publish_preview_spread_sheet(
                df,
                validated_data['spread_sheet_url_shared']
            )
            # Prepare google response like a json to save in DB
            validated_data['google_response'] = google_response

        else:  # restaurant_models.Report.OutputType.JSON
            schedule_ant = reporte_comidas.generate(
                validated_data['date_from'],
                validated_data['date_to'],
                company_obj
            )
            validated_data['dataframe_json'] = list(schedule_ant)

        report_obj = super().create(validated_data)
        return report_obj

    def to_representation(self, instance: restaurant_models.Report):
        report_rep = super().to_representation(instance)
        # Si se necesita obtener la Google sheets se elimina la parte de json 
        if instance.output_type == restaurant_models.Report.OutputType.GSHEET:
            del report_rep['dataframe_json']
        return report_rep


class FoodCaller(serializers.ModelSerializer):
    class Meta:
        model = restaurant_models.FoodCaller
        fields = '__all__'
        read_only_fields = ['admin']

    def validate(self, attrs):
        user_obj = self.context['user']
        if not user_obj.is_superuser:
            raise serializers.ValidationError({'default_message': 'No permissions'}, code=status.HTTP_401_UNAUTHORIZED)
        return super().validate(attrs)

    def create(self, validated_data):
        user_obj = self.context['user']
        validated_data['admin'] = user_obj

        # Llamar a discord
        food_spanish_name = {
            restaurant_models.FoodCaller.FoodType.BREAKFAST: '**el desayuno** :cooking: :croissant:',
            restaurant_models.FoodCaller.FoodType.LUNCH: '**el almuerzo** :shallow_pan_of_food:',
            restaurant_models.FoodCaller.FoodType.DINNER: '**la comida** :taco:',
        }

        food_type = validated_data['food_type']
        message = [
            f"@everyone ya está {food_spanish_name[food_type]}"
        ]

        discord.notification(content=message, webhook_name='food_caller')
        
        return super().create(validated_data)


class FoodTransferCreate(serializers.Serializer):
    """Serializer para transferir una comida a otro colaborador"""
    to_colaborator = serializers.PrimaryKeyRelatedField(
        queryset=dashboard_models.Colaborator.objects.all()
    )
    food_type = serializers.ChoiceField(choices=restaurant_models.FoodTransfer.FoodType.choices)

    def validate(self, attrs):
        from_colaborator = self.context['colaborator']
        to_colaborator = attrs['to_colaborator']
        food_type = attrs['food_type']
        today = self.context['today']
        today_date = today.date()

        # No puede transferirse a sí mismo
        if from_colaborator == to_colaborator:
            raise serializers.ValidationError({'to_colaborator': ['No puedes transferirte comida a ti mismo']})

        # Obtener ScheduleDay del origen
        from_schedule_day = dashboard_utils.get_schedule_day(from_colaborator, today_date)
        if not from_schedule_day or not getattr(from_schedule_day, food_type):
            raise serializers.ValidationError({'food_type': ['No tienes esta comida marcada para hoy']})

        # Verificar que la comida no haya sido confirmada en el restaurante
        if getattr(from_schedule_day, f'{food_type}_confirmed', False):
            raise serializers.ValidationError({'food_type': ['Esta comida ya fue confirmada en el restaurante y no puede ser transferida']})

        # Verificar que el horario límite ya pasó
        company_obj = from_colaborator.company.first()
        food_type_clean = food_type.split('_vegan')[0] if '_vegan' in food_type else food_type
        day_name = today.strftime('%A').lower()

        if not food_request_limit.is_past_food_limit(company_obj.id, day_name, today, food_type_clean):
            raise serializers.ValidationError({'food_type': ['Aún puedes cancelar esta comida normalmente, el horario límite no ha pasado']})

        # Verificar que no exista ya una transferencia activa para esta comida/día
        active_statuses = [restaurant_models.FoodTransfer.Status.PENDING, restaurant_models.FoodTransfer.Status.VACANT]
        if restaurant_models.FoodTransfer.objects.filter(
            from_colaborator=from_colaborator, food_type=food_type, date=today_date,
            status__in=active_statuses
        ).exists():
            raise serializers.ValidationError({'food_type': ['Ya tienes una transferencia o vacante activa para esta comida hoy']})

        # Obtener ScheduleDay del destino
        to_schedule_day = dashboard_utils.get_schedule_day(to_colaborator, today_date)
        if not to_schedule_day:
            raise serializers.ValidationError({'to_colaborator': ['El colaborador destino no tiene horario para hoy']})

        if getattr(to_schedule_day, food_type):
            raise serializers.ValidationError({'to_colaborator': ['El colaborador destino ya tiene esta comida marcada']})

        attrs['from_colaborator'] = from_colaborator
        attrs['from_schedule_day'] = from_schedule_day
        attrs['to_schedule_day'] = to_schedule_day
        attrs['today_date'] = today_date
        return attrs

    def create(self, validated_data):
        # No se mueve la comida aún, queda pendiente de aceptación
        return restaurant_models.FoodTransfer.objects.create(
            from_colaborator=validated_data['from_colaborator'],
            to_colaborator=validated_data['to_colaborator'],
            food_type=validated_data['food_type'],
            date=validated_data['today_date'],
            status=restaurant_models.FoodTransfer.Status.PENDING,
            from_schedule_day=validated_data['from_schedule_day'],
            to_schedule_day=validated_data['to_schedule_day'],
        )


class FoodVacate(serializers.Serializer):
    """Serializer para dejar una comida vacante"""
    food_type = serializers.ChoiceField(choices=restaurant_models.FoodTransfer.FoodType.choices)

    def validate(self, attrs):
        from_colaborator = self.context['colaborator']
        food_type = attrs['food_type']
        today = self.context['today']
        today_date = today.date()

        # Obtener ScheduleDay del origen
        from_schedule_day = dashboard_utils.get_schedule_day(from_colaborator, today_date)
        if not from_schedule_day or not getattr(from_schedule_day, food_type):
            raise serializers.ValidationError({'food_type': ['No tienes esta comida marcada para hoy']})

        # Verificar que la comida no haya sido confirmada en el restaurante
        if getattr(from_schedule_day, f'{food_type}_confirmed', False):
            raise serializers.ValidationError({'food_type': ['Esta comida ya fue confirmada en el restaurante y no puede dejarse vacante']})

        # Verificar que el horario límite ya pasó
        company_obj = from_colaborator.company.first()
        food_type_clean = food_type.split('_vegan')[0] if '_vegan' in food_type else food_type
        day_name = today.strftime('%A').lower()

        if not food_request_limit.is_past_food_limit(company_obj.id, day_name, today, food_type_clean):
            raise serializers.ValidationError({'food_type': ['Aún puedes cancelar esta comida normalmente, el horario límite no ha pasado']})

        # Verificar que no exista ya una transferencia activa para esta comida/día
        active_statuses = [restaurant_models.FoodTransfer.Status.PENDING, restaurant_models.FoodTransfer.Status.VACANT]
        if restaurant_models.FoodTransfer.objects.filter(
            from_colaborator=from_colaborator, food_type=food_type, date=today_date,
            status__in=active_statuses
        ).exists():
            raise serializers.ValidationError({'food_type': ['Ya tienes una transferencia o vacante activa para esta comida hoy']})

        attrs['from_colaborator'] = from_colaborator
        attrs['from_schedule_day'] = from_schedule_day
        attrs['today_date'] = today_date
        return attrs

    def create(self, validated_data):
        from_schedule_day = validated_data['from_schedule_day']
        food_type = validated_data['food_type']

        # Quitar comida del origen
        setattr(from_schedule_day, food_type, False)
        from_schedule_day.save()

        return restaurant_models.FoodTransfer.objects.create(
            from_colaborator=validated_data['from_colaborator'],
            food_type=food_type,
            date=validated_data['today_date'],
            status=restaurant_models.FoodTransfer.Status.VACANT,
            from_schedule_day=from_schedule_day,
        )


class FoodClaim(serializers.Serializer):
    """Serializer para reclamar una comida vacante"""

    def validate(self, attrs):
        colaborator = self.context['colaborator']
        food_transfer = self.context['food_transfer']
        today = self.context['today']
        today_date = today.date()

        if food_transfer.status != restaurant_models.FoodTransfer.Status.VACANT:
            raise serializers.ValidationError({'status': ['Esta comida ya no está disponible']})

        if food_transfer.date != today_date:
            raise serializers.ValidationError({'date': ['Esta comida vacante ya expiró']})

        # Obtener ScheduleDay del reclamante
        to_schedule_day = dashboard_utils.get_schedule_day(colaborator, today_date)
        if not to_schedule_day:
            raise serializers.ValidationError({'schedule': ['No tienes horario para hoy']})

        food_type = food_transfer.food_type
        if getattr(to_schedule_day, food_type):
            raise serializers.ValidationError({'food_type': ['Ya tienes esta comida marcada para hoy']})

        attrs['colaborator'] = colaborator
        attrs['to_schedule_day'] = to_schedule_day
        attrs['food_transfer'] = food_transfer
        return attrs

    def save(self):
        food_transfer = self.validated_data['food_transfer']
        to_schedule_day = self.validated_data['to_schedule_day']
        colaborator = self.validated_data['colaborator']

        # Asignar comida al reclamante
        setattr(to_schedule_day, food_transfer.food_type, True)
        to_schedule_day.save()

        # Actualizar transferencia
        food_transfer.to_colaborator = colaborator
        food_transfer.to_schedule_day = to_schedule_day
        food_transfer.status = restaurant_models.FoodTransfer.Status.CLAIMED
        food_transfer.save()

        return food_transfer


class FoodTransferAccept(serializers.Serializer):
    """Serializer para aceptar una transferencia pendiente"""

    def validate(self, attrs):
        colaborator = self.context['colaborator']
        food_transfer = self.context['food_transfer']
        today = self.context['today']
        today_date = today.date()

        if food_transfer.status != restaurant_models.FoodTransfer.Status.PENDING:
            raise serializers.ValidationError({'status': ['Esta transferencia ya no está pendiente']})

        if food_transfer.date != today_date:
            raise serializers.ValidationError({'date': ['Esta transferencia ya expiró']})

        if food_transfer.to_colaborator != colaborator:
            raise serializers.ValidationError({'to_colaborator': ['Esta transferencia no es para ti']})

        # Verificar que el destinatario aún no tenga esa comida marcada
        to_schedule_day = food_transfer.to_schedule_day
        if getattr(to_schedule_day, food_transfer.food_type):
            raise serializers.ValidationError({'food_type': ['Ya tienes esta comida marcada para hoy']})

        attrs['food_transfer'] = food_transfer
        return attrs

    def save(self):
        food_transfer = self.validated_data['food_transfer']
        from_schedule_day = food_transfer.from_schedule_day
        to_schedule_day = food_transfer.to_schedule_day
        food_type = food_transfer.food_type

        # Mover la comida del origen al destino
        setattr(from_schedule_day, food_type, False)
        setattr(to_schedule_day, food_type, True)
        from_schedule_day.save()
        to_schedule_day.save()

        food_transfer.status = restaurant_models.FoodTransfer.Status.TRANSFERRED
        food_transfer.save()
        return food_transfer


class FoodTransferReject(serializers.Serializer):
    """Serializer para rechazar una transferencia pendiente"""

    def validate(self, attrs):
        colaborator = self.context['colaborator']
        food_transfer = self.context['food_transfer']
        today = self.context['today']
        today_date = today.date()

        if food_transfer.status != restaurant_models.FoodTransfer.Status.PENDING:
            raise serializers.ValidationError({'status': ['Esta transferencia ya no está pendiente']})

        if food_transfer.date != today_date:
            raise serializers.ValidationError({'date': ['Esta transferencia ya expiró']})

        if food_transfer.to_colaborator != colaborator:
            raise serializers.ValidationError({'to_colaborator': ['Esta transferencia no es para ti']})

        attrs['food_transfer'] = food_transfer
        return attrs

    def save(self):
        food_transfer = self.validated_data['food_transfer']
        food_transfer.status = restaurant_models.FoodTransfer.Status.REJECTED
        food_transfer.save()
        return food_transfer


class FoodConfirm(serializers.Serializer):
    """Serializer para confirmar una comida en el restaurante (solo admin)"""
    colaborator_id = serializers.PrimaryKeyRelatedField(
        queryset=dashboard_models.Colaborator.objects.all(),
        source='colaborator'
    )
    food_type = serializers.ChoiceField(choices=restaurant_models.FoodTransfer.FoodType.choices)

    def validate(self, attrs):
        colaborator = attrs['colaborator']
        food_type = attrs['food_type']
        today = self.context['today']
        today_date = today.date()

        schedule_day = dashboard_utils.get_schedule_day(colaborator, today_date)
        if not schedule_day:
            raise serializers.ValidationError({'colaborator_id': ['El colaborador no tiene horario para hoy']})

        if not getattr(schedule_day, food_type):
            raise serializers.ValidationError({'food_type': ['El colaborador no tiene esta comida marcada para hoy']})

        confirmed_field = f'{food_type}_confirmed'
        if getattr(schedule_day, confirmed_field, False):
            raise serializers.ValidationError({'food_type': ['Esta comida ya fue confirmada']})

        attrs['schedule_day'] = schedule_day
        attrs['confirmed_field'] = confirmed_field
        return attrs

    def save(self):
        schedule_day = self.validated_data['schedule_day']
        confirmed_field = self.validated_data['confirmed_field']
        setattr(schedule_day, confirmed_field, True)
        schedule_day.save()
        return schedule_day


class FoodTransferList(serializers.ModelSerializer):
    from_colaborator_name = serializers.SerializerMethodField()
    to_colaborator_name = serializers.SerializerMethodField()

    class Meta:
        model = restaurant_models.FoodTransfer
        fields = ['id', 'from_colaborator', 'from_colaborator_name', 'to_colaborator', 'to_colaborator_name', 'food_type', 'date', 'status', 'created_at']
        read_only_fields = fields

    def get_from_colaborator_name(self, obj):
        return str(obj.from_colaborator)

    def get_to_colaborator_name(self, obj):
        return str(obj.to_colaborator) if obj.to_colaborator else None


class EligibleRecipientRequest(serializers.Serializer):
    """Serializer para validar y obtener colaboradores elegibles para recibir una transferencia de comida"""
    food_type = serializers.ChoiceField(choices=restaurant_models.FoodTransfer.FoodType.choices)

    def validate(self, attrs):
        food_type = attrs['food_type']
        colaborator = self.context['colaborator']
        today = self.context['today']
        today_date = today.date()

        # Verificar que el emisor tiene la comida marcada para hoy
        from_schedule_day = dashboard_utils.get_schedule_day(colaborator, today_date)
        if not from_schedule_day or not getattr(from_schedule_day, food_type, False):
            raise serializers.ValidationError({'food_type': 'No tienes esta comida marcada para hoy'})

        # Verificar que la comida no haya sido confirmada
        if getattr(from_schedule_day, f'{food_type}_confirmed', False):
            raise serializers.ValidationError({'food_type': 'Esta comida ya fue confirmada en el restaurante'})

        # Verificar que el horario límite ya pasó
        company_obj = colaborator.company.first()
        food_type_clean = food_type.split('_vegan')[0] if '_vegan' in food_type else food_type
        day_name = today.strftime('%A').lower()

        if not food_request_limit.is_past_food_limit(company_obj.id, day_name, today, food_type_clean):
            raise serializers.ValidationError({'food_type': 'El horario límite aún no ha pasado'})

        # Verificar que no exista ya una transferencia activa para esta comida/día
        active_statuses = [restaurant_models.FoodTransfer.Status.PENDING, restaurant_models.FoodTransfer.Status.VACANT]
        food_transfer_query = restaurant_models.FoodTransfer.objects.filter(
            from_colaborator=colaborator,
            food_type=food_type,
            date=today_date,
            status__in=active_statuses
        )
        if food_transfer_query.exists():
            raise serializers.ValidationError({'food_type': 'Ya tienes una transferencia o vacante activa para esta comida hoy'})

        attrs['colaborator'] = colaborator
        attrs['today_date'] = today_date
        return attrs

    def get_eligible_recipients(self):
        """Retorna el queryset de colaboradores elegibles"""
        food_type = self.validated_data['food_type']
        colaborator = self.validated_data['colaborator']
        today_date = self.validated_data['today_date']

        # Buscar colaboradores elegibles
        collaborator_query = dashboard_models.Colaborator.objects.filter(
            user__is_active=True,
        )
        # TODO: Por ahora no se tiene en cuenta que el receptor sea de la misma empresa
        # porque la app funciona a nivel de colaborador, no de empresa. Si en el futuro se quiere restringir a la misma empresa, se puede agregar un filtro por company=colaborator.company.first()
        collaborator_query = collaborator_query.exclude(pk=colaborator.pk).select_related('user')

        # Obtener todos los schedule days en una sola query (optimización)
        schedule_days = dashboard_utils.get_schedule_days_bulk(collaborator_query, today_date)

        eligible = []
        for collaborator_obj_i in collaborator_query:
            to_schedule_day = schedule_days.get(collaborator_obj_i.pk)
            if to_schedule_day and not getattr(to_schedule_day, food_type, True):
                eligible.append({'colaborator_id': collaborator_obj_i.pk, 'name': str(collaborator_obj_i)})

        return eligible


class EligibleRecipient(serializers.Serializer):
    """Colaborador elegible para recibir una transferencia de comida"""
    colaborator_id = serializers.IntegerField()
    name = serializers.CharField()


class AccumulatedFoodAccount(serializers.Serializer):
    date = serializers.DateField()