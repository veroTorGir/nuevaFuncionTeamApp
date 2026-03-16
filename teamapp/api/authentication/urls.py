from api.authentication.views import DiscordLogin, DiscordMakeUrl
from django.urls import path, include
from django.http import JsonResponse
from dj_rest_auth.views import PasswordResetConfirmView


def socialaccount_signup_fallback(request):
    """Fallback view for socialaccount_signup URL name.
    This should never be reached when SOCIALACCOUNT_AUTO_SIGNUP=True,
    but is registered so allauth's internal reverse() doesn't fail.
    """
    return JsonResponse(
        {"detail": "Social signup is handled automatically. Please retry login."},
        status=400
    )


urlpatterns = [
    # dj-rest-auth endpoints (login, logout, password reset)
    path('', include('dj_rest_auth.urls')),
    path('password/reset/confirm/', PasswordResetConfirmView.as_view(), name='api_password_reset_confirm'),
    # registration and social endpoints
    # path('registration/', include('dj_rest_auth.registration.urls')),
    path('discord/', DiscordLogin.as_view(), name='discord_login'),
    path('discord/make_url/', DiscordMakeUrl.as_view(), name='discord_login_make_url'),
    # Fallback: allauth needs this URL name to exist for reverse() during social signup
    path('socialaccount/signup/', socialaccount_signup_fallback, name='socialaccount_signup'),
]