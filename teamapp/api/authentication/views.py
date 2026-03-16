import logging

from api.authentication import serializers
from allauth.socialaccount.models import SocialApp
from allauth.socialaccount.providers.discord.views import DiscordOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from authentication.rol import collaborator as collaborator_rol
from dashboard import models as dashboard_models
from dj_rest_auth.registration.views import SocialLoginView
from django.conf import settings
from rest_framework import views, status
from rest_framework.response import Response

logger = logging.getLogger(__name__)


# The actual version of dj-rest-auth and django-allauth are incompatible,
# so we need to create a custom OAuth2Client to quick the 'scope' parameter correctly
class OAuth2ClientCustom(OAuth2Client):
    def __init__(
        self,
        request,
        consumer_key,
        consumer_secret,
        access_token_method,
        access_token_url,
        callback_url,
        scope,
        scope_delimiter=" ",
        headers=None,
        basic_auth=False,
    ):
        super().__init__(
            request,
            consumer_key,
            consumer_secret,
            access_token_method,
            access_token_url,
            callback_url,
            scope_delimiter,
            headers,
            basic_auth
        )


class DiscordLogin(SocialLoginView):
    adapter_class = DiscordOAuth2Adapter
    callback_url = settings.DISCORD_CALLBACK_URL
    client_class = OAuth2ClientCustom

    def post(self, request, *args, **kwargs):
        # Initialize request and serializer
        self.request = request
        self.serializer = self.get_serializer(data=self.request.data)
        self.serializer.is_valid(raise_exception=True)
        self.login()

        # Validate self.user is in Discord
        if not collaborator_rol.verify_collaborator_email(self.user.email):
            logger.warning('Discord login rejected: unauthorized email=%s', self.user.email)
            return Response(
                {"detail": "El correo electrónico no está autorizado para acceder."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Sync discord_id on an existing Colaborator that was matched by email
        # (users pre-created before Discord login won't have discord_id set yet)
        discord_account = self.user.socialaccount_set.filter(provider='discord').first()
        if discord_account:
            try:
                colaborator = self.user.colaborator
                if not colaborator.discord_id:
                    colaborator.discord_id = discord_account.uid
                    colaborator.save(update_fields=['discord_id'])
                    logger.info('Discord login: synced discord_id=%s for user=%s', discord_account.uid, self.user.email)
            except dashboard_models.Colaborator.DoesNotExist:
                pass

        # get query params from request
        rol_name = request.query_params.get('state', '')

        if rol_name == 'colaborator':
            collaborator_rol.assign_collaborator_rol(self.user)
            logger.info('Discord login: assigned colaborator role to user=%s', self.user.email)

        logger.info('Discord login: success user=%s', self.user.email)
        return self.get_response()


class DiscordMakeUrl(views.APIView):
    authentication_classes = []
    permission_classes = []
    serializer_class = serializers.DiscordMakeUrl
    # throttle_classes = [throttles.LoginThrottle]
    
    def post(self, request):
        """Generates the Discord OAuth2 authorization URL
        Args:
            request (Request): The request object containing the redirect_uri and state.
        Returns:
            Response: A response object containing the generated URL or errors.
        """
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)


        # client_id can be stored in SocialApp (admin) or in settings
        app = SocialApp.objects.filter(provider='discord').first()
        if not app:
            return Response({"detail": "Discord SocialApp not configured."}, status=status.HTTP_501_NOT_IMPLEMENTED)
        client_id = app.client_id

        redirect_uri = settings.DISCORD_CALLBACK_URL
        scope = "identify+email+guilds"
        response_type = "code"
        state = serializer.validated_data.get('state', '')
        url = f"https://discord.com/oauth2/authorize?client_id={client_id}&response_type={response_type}&redirect_uri={redirect_uri}&scope={scope}&state={state}"

        return Response({"url": url}, status=status.HTTP_200_OK)
        