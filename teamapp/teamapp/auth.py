import logging

from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from dj_rest_auth.serializers import UserDetailsSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

logger = logging.getLogger(__name__)


class DiscordSocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        """
        Intercepts the Discord social login before allauth processes it.
        Connects the incoming Discord account to an existing user by:
          1. discord_id stored in Colaborator (admin pre-created with discord_id)
          2. email match (pre-created user with same email as Discord account)
        Without this, allauth raises NoReverseMatch or "email already exists" errors.

        Authorization is checked before connecting to avoid persisting a SocialAccount
        for unauthorized emails even when the view later returns 403.
        """
        if sociallogin.is_existing:
            return

        from authentication.rol.collaborator import verify_collaborator_email
        from dashboard import models as dashboard_models

        # 1. Match by discord_id stored in Colaborator.
        # If a Colaborator already has this discord_id the user is implicitly authorized
        # (they were registered by an admin), so no extra email check is needed.
        discord_uid = sociallogin.account.uid
        colaborator = (
            dashboard_models.Colaborator.objects
            .filter(discord_id=discord_uid)
            .select_related('user')
            .first()
        )
        if colaborator:
            logger.info(
                'Discord pre_social_login: matched by discord_id=%s → user=%s',
                discord_uid, colaborator.user.email,
            )
            sociallogin.connect(request, colaborator.user)
            return

        # 2. Match by email (pre-created user with same email as Discord account).
        # Only connect if the email passes the same authorization rules used by the view,
        # otherwise the SocialAccount would be saved to DB before the view can return 403.
        email = next(
            (ea.email for ea in sociallogin.email_addresses if ea.verified),
            None,
        ) or next(
            (ea.email for ea in sociallogin.email_addresses),
            None,
        )
        if not email:
            logger.warning('Discord pre_social_login: no email in sociallogin, discord_id=%s', discord_uid)
            return

        if not verify_collaborator_email(email):
            logger.warning('Discord pre_social_login: unauthorized email=%s discord_id=%s', email, discord_uid)
            return

        User = get_user_model()
        try:
            existing_user = User.objects.get(email=email)
            logger.info(
                'Discord pre_social_login: matched by email=%s discord_id=%s → user=%s',
                email, discord_uid, existing_user.email,
            )
            sociallogin.connect(request, existing_user)
        except User.DoesNotExist:
            logger.info('Discord pre_social_login: no existing user for email=%s, new account will be created', email)


class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        try:
            # Validacion machetera de si el campo es un correo o username
            if "@" in username:
                user = UserModel.objects.get(email=username)
            else:
                user = UserModel.objects.get(username=username)

        except UserModel.DoesNotExist:
            return None
        else:
            if user.check_password(password):
                return user
        return None
    


class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        token['groups'] = list(user.groups.values_list('name', flat=True))

        return token
    

class MyUserDetailsSerializer(UserDetailsSerializer):
    def to_representation(self, instance):
        ret = super().to_representation(instance)
        ret['groups'] = list(instance.groups.values_list('name', flat=True))

        # Add colaborator_id if user has colaborator role
        if 'colaborator' in ret['groups'] and instance.colaborator:
            ret['colaborator_id'] = instance.colaborator.id

        # TODO: add more roles here

        return ret