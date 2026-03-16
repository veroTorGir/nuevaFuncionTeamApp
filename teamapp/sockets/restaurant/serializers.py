from rest_framework import serializers
from dashboard import models
from django.contrib.admin.models import LogEntry, CHANGE
from django.contrib.contenttypes.models import ContentType
from restaurant.utils import update_schedute_day, food_request_limit


class ScheduleDay(serializers.ModelSerializer):
    class Meta:
        model = models.ScheduleDay
        fields = '__all__'
        read_only_fields = [
            'day',
            'room',
        ]

    def validate(self, attrs):
        user_obj = self.context.get('user')
        schedule_day_obj = self.instance

        is_superuser = user_obj.is_superuser
        is_admin_restaurant = user_obj.groups.filter(name='admin_restaurant').exists()
        is_collaborator = user_obj.groups.filter(name='colaborator').exists()

        if is_superuser or is_admin_restaurant:
            # NOTE: Permitir edición de ScheduleDay a superusuarios y administradores de restaurante
            pass

        elif not is_superuser and is_collaborator:
            # NOTE: Si es un colaborador, se valida que el horario no exceda el límite para solicitar comida
            colaborator_obj = user_obj.colaborator
            
            # TODO: Permitir recibir el company_obj desde el contexto
            # NOTE: Se toma la primera que se encuentre dado que la mayoría de usuario pertenecen a una sola empresa
            company_obj = colaborator_obj.company.first()

            
            is_in_limit = food_request_limit.can_the_food_be_requested(
                company_obj=company_obj,
                schedule_day_obj=schedule_day_obj,
                schedule_day_data=attrs
            )

            if not is_in_limit:
                errors = {
                    'food_limit': ['you can not request this food at this time']
                }
                raise serializers.ValidationError(errors)

        else:
            errors = {
                'user': ['you do not have permission to edit this schedule day']
            }
            raise serializers.ValidationError(errors)


        # Validar que el ScheduleDay esté asociado al usuario
        # Validar que el ScheduleDay a editar sea el de el hoy
        owner, is_today = update_schedute_day.validate_ownership_and_istoday(
            self.context.get('user'),
            self.context.get('date_now'),
            schedule_day_obj,
        )

        if not owner:
            errors = {
                'owner': ['the schedule day is not yours']
            }
            raise serializers.ValidationError(errors)

        if not is_today:
            errors = {
                'is_today': ['the schedule day is not editable']
            }
            raise serializers.ValidationError(errors)

        return super().validate(attrs)
    

    def update(self, instance, validated_data):
        # Registrar historial de cambios para modelo ScheduleDay
        user_obj = self.context.get('user')
        LogEntry.objects.log_action(
            user_id         = user_obj.pk, 
            content_type_id = ContentType.objects.get_for_model(instance).pk,
            object_id       = instance.pk,
            object_repr     = repr(instance),
            action_flag     = CHANGE,
            change_message  = str(validated_data)
        )

        return super().update(instance, validated_data)