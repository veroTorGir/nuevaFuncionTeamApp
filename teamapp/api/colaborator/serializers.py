import hmac
import hashlib
from api.utils import (
    colaborator as utils_colabotator,
)
from dashboard import models as dashboard_models, utils as dashboard_utils
from django.conf import settings
from rest_framework import serializers, status
from store import models as store_models


class ColaboratorCreateProfile(serializers.ModelSerializer):
    document_number = serializers.CharField(required=True, allow_blank=False)
    place = serializers.IntegerField(required=True)
    
    class Meta:
        model = dashboard_models.Colaborator
        fields = ['document_number', 'place', 'public_key']

    @staticmethod
    def auto_complete_profile(colaborator_obj):
        """
        Obtain external information for a colaborator.
        
        Args:
            colaborator_obj: Colaborator model instance
        Returns:
            dict with external information
        """
        # TODO: Implement external info fetching logic
        # colaborator_obj = utils_colabotator.set_position(colaborator_obj)
        # colaborator_obj = utils_colabotator.set_birthday(colaborator_obj)
        # colaborator_obj = utils_colabotator.set_company(colaborator_obj)
        # colaborator_obj = utils_colabotator.set_phone(colaborator_obj)

        # TODO: Set default door about colaborator's place and company
        # colaborator_obj = utils_colabotator.set_default_door(colaborator_obj)

        # Set default room where colaborator can access
        schedule_room_obj = dashboard_models.ScheduleRoom.objects.get(name='Virtual')
        colaborator_obj.rooms.add(schedule_room_obj)

        # Set Priority schedule config and mark Monday to Friday as working days
        colaborator_obj.priorized = True
        # Number of days per week
        colaborator_obj.number_of_days = 5
        colaborator_obj.monday = True
        colaborator_obj.tuesday = True
        colaborator_obj.wednesday = True
        colaborator_obj.thursday = True
        colaborator_obj.friday = True
        colaborator_obj.saturday = False
        colaborator_obj.sunday = False
        colaborator_obj.save()

        # Set default schedule about colaborator's place and company
        document = dashboard_utils.create_schedule_document_mock(colaborator_obj)
        colaborator_query = dashboard_models.Colaborator.objects.filter(id=colaborator_obj.id)
        _ = dashboard_utils.schedule_structure(colaborator_query, document)

        # Create balance for colaborator only if public key is valid
        if colaborator_obj.public_key.startswith('0x'):
            store_models.Balance.objects.get_or_create(
                colaborator=colaborator_obj
            )

        return colaborator_obj


    def validate(self, attrs):
        user_obj = self.context['user_obj']

        # Check document_number first so that users who already have an account
        # (registered under a different user object) get a clear message before
        # any role or profile checks run. The message is intentionally vague to
        # avoid revealing whether the document number itself exists.
        if dashboard_models.Colaborator.objects.filter(document_number=attrs.get('document_number')).exists():
            raise serializers.ValidationError(
                {'errors': ["Ya existe una cuenta registrada para este perfil. Por favor inicia sesión."]},
                code=status.HTTP_400_BAD_REQUEST
            )

        if not user_obj.groups.filter(name='colaborator').exists():
            raise serializers.ValidationError(
                {'errors': ["El usuario no tiene el rol de colaborador."]},
                code=status.HTTP_403_FORBIDDEN
            )

        # Validate if user already has a colaborator profile
        if dashboard_models.Colaborator.objects.filter(user=user_obj).exists():
            raise serializers.ValidationError(
                {'errors': ["El usuario ya tiene un perfil de colaborador."]},
                code=status.HTTP_400_BAD_REQUEST
            )

        # Validate public_key is unique (temporal until we have a better way to identify colaborators)
        if attrs.get('public_key') and dashboard_models.Colaborator.objects.filter(public_key=attrs.get('public_key')).exists():
            raise serializers.ValidationError(
                {'errors': ["La clave pública no es válida."]},
                code=status.HTTP_400_BAD_REQUEST
            )

        # Validate place exists
        place_id = attrs.get('place')
        try:
            dashboard_models.Place.objects.get(pk=place_id)
        except dashboard_models.Place.DoesNotExist:
            raise serializers.ValidationError(
                {'errors': ["El lugar especificado no existe."]},
                code=status.HTTP_400_BAD_REQUEST
            )

        return super().validate(attrs)


    def create(self, validated_data):
        user_obj = self.context['user_obj']

        socialaccount_obj = user_obj.socialaccount_set.filter(provider='discord').first()

        place_id = validated_data.pop('place')
        place_obj = dashboard_models.Place.objects.get(pk=place_id)
        discord_id = socialaccount_obj.uid if socialaccount_obj else ''

        colaborator_obj = dashboard_models.Colaborator.objects.create(
            user=user_obj,
            document_number=validated_data.get('document_number'),
            place=place_obj,
            public_key=validated_data.get('public_key'),
            discord_id=discord_id,
        )
        colaborator_obj = self.auto_complete_profile(colaborator_obj)

        # download discord_profile_picture and set it as colaborator_obj profile picture
        discord_profile_picture = socialaccount_obj.get_avatar_url() if socialaccount_obj else ''
        if discord_profile_picture:
            dashboard_utils.download_and_set_profile_picture(
                colaborator_obj,
                discord_profile_picture
            )

        return colaborator_obj


    def to_representation(self, instance):
        return {
            'id': instance.id,
            'user_id': instance.user.id,
            'document_number': instance.document_number,
            'place': {
                'id': instance.place.id,
                'name': instance.place.name,
            },
            'public_key': instance.public_key,
        }


class ColaboratorUpdateProfile(serializers.ModelSerializer):
    class Meta:
        model = dashboard_models.Colaborator
        fields = ['phone', 'birthday', 'gender', 'profile_picture', 'document_type', 'document_number', 'public_key']

    def validate_document_number(self, value):
        if dashboard_models.Colaborator.objects.filter(document_number=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("Ya existe un colaborador con este número de documento.")
        return value

    def validate_public_key(self, value):
        if value and dashboard_models.Colaborator.objects.filter(public_key=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("La clave pública ya está en uso.")
        return value

    def to_representation(self, instance):
        return {
            'id': instance.id,
            'phone': instance.phone,
            'birthday': instance.birthday,
            'gender': instance.gender,
            'profile_picture': instance.profile_picture.url if instance.profile_picture else None,
            'document_type': instance.document_type,
            'document_number': instance.document_number,
            'public_key': instance.public_key,
        }


class UWattEvent(serializers.Serializer):
    id = serializers.CharField(max_length=22)
    webhookId = serializers.CharField(max_length=19)
    createdAt = serializers.DateTimeField()
    type = serializers.CharField(max_length=100)
    event = serializers.JSONField()


    def __is_valid_signature_for_string_body(self, body: str, signature: str, signing_key: str)->bool:
        digest = hmac.new(
            bytes(signing_key, "utf-8"),
            msg=bytes(body, "utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()
        
        return signature == digest


    def validate(self, attrs):
        body_raw = self.context['body_raw']
        signature = self.context['signature']
        signing_key = settings.CONFIG_ALCHEMY['signature_key']

        body_validation = self.__is_valid_signature_for_string_body(body_raw, signature, signing_key)

        if not body_validation:
            raise serializers.ValidationError({'errors': ["Not authorized"]}, code=status.HTTP_401_UNAUTHORIZED)
        
        return super().validate(attrs)


    def create(self, validated_data):

        uwatt_event_obj, created = store_models.UWattEvent.objects.get_or_create(
            event_id=validated_data.get('id'),
            defaults={
                "webhook_id": validated_data.get('webhookId'),
                "event_created_at": validated_data.get('createdAt'),
                "type": validated_data.get('type'),
                "event": validated_data.get('event'),
            }
        )

        # Recargar cuenta
        if created:
            uwatt_event_obj = utils_colabotator.uwatt_event_processing(uwatt_event_obj)

        return uwatt_event_obj
    
