from datetime import timedelta
from pathlib import Path


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

import os
import re
from dotenv import load_dotenv

dotenv_path = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path)

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY')
DEBUG = bool(os.getenv('DJANGO_DEBUG', False))
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', '127.0.0.1').split(',')


CORS_URLS_REGEX = r'^/(api|accounts|ws|dashboard|store|restaurant)/.*$'
CORS_ORIGIN_WHITELIST = os.getenv('CORS_ORIGIN_WHITELIST', '').split(',')
CORS_ALLOWED_ORIGIN_REGEXES = [r'^' + re.escape(h) + '/.*$' for h in CORS_ORIGIN_WHITELIST]
CSRF_TRUSTED_ORIGINS = os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')

CORS_ALLOW_CREDENTIALS = True

# Application definition

INSTALLED_APPS = [
    'daphne',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'rest_framework_simplejwt',
    'dj_rest_auth',
    'corsheaders',
    'celery',
    'django_filters',
    'django_celery_beat',
    'django_celery_results',
    'drf_spectacular',
    'django.contrib.sites',

    # django-allauth and social providers
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.discord',
    # registration support for dj-rest-auth
    'dj_rest_auth.registration',
]

# Own apps
INSTALLED_APPS += [
    'api',
    'authentication',
    'dashboard',
    'restaurant',
    'sockets',
    'store',
    'store_signals',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',  # mantener/colocar aquí
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'teamapp.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.media',
            ],
        },
    },
]

#WSGI_APPLICATION = 'teamapp.wsgi.application'
ASGI_APPLICATION = 'teamapp.asgi.application'

# EMAIL CONFIG
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND')
EMAIL_HOST = os.getenv('EMAIL_HOST')
EMAIL_PORT = os.getenv('EMAIL_PORT')
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL')


# Database
# https://docs.djangoproject.com/en/3.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('POSTGRES_DB'),
        'USER': os.getenv('POSTGRES_USER'),
        'PASSWORD': os.getenv('POSTGRES_PASSWORD'),
        'HOST': os.getenv('POSTGRES_HOST'),
        'PORT': os.getenv('POSTGRES_PORT'),
    }
}


# Password validation
# https://docs.djangoproject.com/en/3.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


AUTHENTICATION_BACKENDS = [
    # default model backend
    'django.contrib.auth.backends.ModelBackend',
    # allauth backend (allows social auth)
    'allauth.account.auth_backends.AuthenticationBackend',
    # custom email backend (kept for existing behavior)
    'teamapp.auth.EmailBackend',
]

# Internationalization
# https://docs.djangoproject.com/en/3.2/topics/i18n/

LANGUAGE_CODE = 'es-co'

TIME_ZONE = 'America/Bogota'

USE_I18N = True

USE_L10N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/3.2/howto/static-files/

STATIC_URL = '/static_main/'
STATIC_ROOT = BASE_DIR / '..' / 'static_main'
STATICFILES_DIRS = [
    BASE_DIR / 'authentication' / 'statics',
    BASE_DIR / 'dashboard' / 'statics',
    BASE_DIR / 'restaurant' / 'statics',
    BASE_DIR / 'store' / 'statics'
]

MEDIA_ROOT = BASE_DIR / '..' / 'media'
MEDIA_URL = '/media/'

# Default primary key field type
# https://docs.djangoproject.com/en/3.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# REDIS CONFIG
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = os.getenv("REDIS_PORT", 6379)
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [(REDIS_HOST, int(REDIS_PORT))],
        },
    },
}

# CELERY CONFIG
CELERY_BROKER_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}/0'
CELERY_CACHE_BACKEND = 'django-cache'
CELERY_RESULT_BACKEND = 'django-db'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_RESULT_EXTENDED = True

# CELERY BEAT CONFIG
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# DJANGO REST FRAMEWORK

REST_FRAMEWORK = {
    # Use Django's standard `django.contrib.auth` permissions,
    # or allow read-only access for unauthenticated users.
    'DEFAULT_AUTHENTICATION_CLASSES':[
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'dj_rest_auth.jwt_auth.JWTCookieAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAdminUser'
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'TeamApp API',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SERVE_AUTHENTICATION': ['rest_framework.authentication.SessionAuthentication'],
    'SERVE_PERMISSIONS': ['rest_framework.permissions.IsAdminUser'],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=90),
    "ROTATE_REFRESH_TOKENS": False,
    "BLACKLIST_AFTER_ROTATION": False,
    "UPDATE_LAST_LOGIN": False,

    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "VERIFYING_KEY": "",
    "AUDIENCE": None,
    "ISSUER": None,
    "JSON_ENCODER": None,
    "JWK_URL": None,
    "LEEWAY": 0,

    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
    "USER_AUTHENTICATION_RULE": "rest_framework_simplejwt.authentication.default_user_authentication_rule",

    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_TYPE_CLAIM": "token_type",
    "TOKEN_USER_CLASS": "rest_framework_simplejwt.models.TokenUser",

    "JTI_CLAIM": "jti",

    "SLIDING_TOKEN_REFRESH_EXP_CLAIM": "refresh_exp",
    "SLIDING_TOKEN_LIFETIME": timedelta(minutes=5),
    "SLIDING_TOKEN_REFRESH_LIFETIME": timedelta(days=1),

    "TOKEN_OBTAIN_SERIALIZER": "teamapp.auth.MyTokenObtainPairSerializer",
    "TOKEN_REFRESH_SERIALIZER": "rest_framework_simplejwt.serializers.TokenRefreshSerializer",
    "TOKEN_VERIFY_SERIALIZER": "rest_framework_simplejwt.serializers.TokenVerifySerializer",
    "TOKEN_BLACKLIST_SERIALIZER": "rest_framework_simplejwt.serializers.TokenBlacklistSerializer",
    "SLIDING_TOKEN_OBTAIN_SERIALIZER": "rest_framework_simplejwt.serializers.TokenObtainSlidingSerializer",
    "SLIDING_TOKEN_REFRESH_SERIALIZER": "rest_framework_simplejwt.serializers.TokenRefreshSlidingSerializer",
}

# DJ REST AUTH CONFIG
REST_AUTH_SERIALIZERS = {
    'USER_DETAILS_SERIALIZER': 'teamapp.auth.MyUserDetailsSerializer',
}

REST_USE_JWT = False
REST_SESSION_LOGIN = True

# Configuración de Sites Framework
SITE_ID = 1  # Asegúrate de tener este ID en la tabla django_site
SITE_NAME = 'TeamApp'  # Nombre exacto que queremos en los correos
SITE_DOMAIN = 'teamapp.uner.gy'  # Dominio principal que aparecerá en los correos

# URLs para reset de contraseña (usando el frontend)
FRONTEND_DOMAIN = 'teamappspa.uner.gy'
FRONTEND_PROTOCOL = 'https'

# Tiempo de expiración del token de reset
PASSWORD_RESET_TIMEOUT = 3600  # 1 hora

# Configuración específica para dj-rest-auth
REST_AUTH = {
    'PASSWORD_RESET_USE_SITES_DOMAIN': False,  # Usaremos nuestro dominio personalizado
    'OLD_PASSWORD_FIELD_ENABLED': True,
    'REGISTER_PERMISSION_CLASSES': ('rest_framework.permissions.AllowAny',),
    'USE_JWT': True,
}

# django-allauth / social account configuration
ACCOUNT_EMAIL_VERIFICATION = 'optional'
ACCOUNT_LOGIN_METHODS = {'email', 'username'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'username*', 'password1*', 'password2*']
# SOCIALACCOUNT_PROVIDERS = {
#     'discord': {
#         'APP': {
#             # Provide these via environment variables or in Django admin SocialApp
#             'client_id': os.getenv('DISCORD_CLIENT_ID', '811763502926397460'),
#             'secret': os.getenv('DISCORD_CLIENT_SECRET', 'rtcrKH0RkkPDHqA1r5DXCi69ZbEeH5t7'),
#             'key': ''
#         },
#         'SCOPE': ['identify', 'email', 'guilds']
#     }
# }
SOCIALACCOUNT_AUTO_SIGNUP = True  # Auto-create users on social login (no redirect to signup form)
SOCIALACCOUNT_ADAPTER = 'teamapp.auth.DiscordSocialAccountAdapter'  # Handles matching to pre-existing users
DISCORD_CALLBACK_URL = os.getenv('DISCORD_CALLBACK_URL', 'http://localhost:8000/api/accounts/discord/')
# ACCOUNTS_SIGNUP_FIELDS = {
#     'username': {
#         'required': True,
#     },
#     'email': {
#         'required': True,
#     },
# }


# CUSTOM CONFIG

CONFIG_ALCHEMY = {
    'signature_key': os.getenv('ALCHEMY_SIGNATURE_KEY'),
}

CONFIG_CURRENCY = {
    'local': {
        'name': os.getenv('CURRENCY_LOCAL_NAME', 'Peso Colombiano'),
        'symbol': os.getenv('CURRENCY_LOCAL_SYMBOL', 'COP'),
        'decimal': os.getenv('CURRENCY_LOCAL_DECIMAL', 2),
        'address': os.getenv('CURRENCY_LOCAL_MINT', '0x0'),
    },
    'alternate': {
        'name': os.getenv('CURRENCY_ALTERNATE_NAME', 'UWatt'),
        'symbol': os.getenv('CURRENCY_ALTERNATE_SYMBOL', 'uWatt'),
        'decimal': os.getenv('CURRENCY_ALTERNATE_DECIMAL', 18),
        'address': os.getenv('CURRENCY_ALTERNATE_MINT', '0x1'),
    }
}

CONFIG_DISCORD = {
    'webhook': {
        'tiendita': os.getenv('DISCORD_WEBHOOK_TIENDITA'),
        'food_caller': os.getenv('DISCORD_WEBHOOK_FOOD_CALLER'),
    },
    'token':  os.getenv('DISCORD_TOKEN')
}

CONFIG_EXTERNAL_SERVICE = {
    'gaming': {
        'host': os.getenv('EXTERNAL_SERVICE_GAMING_HOST'),
        'people_endpoint': os.getenv('EXTERNAL_SERVICE_GAMING_PEOPLE_ENDPOINT'),
        'authorization': os.getenv('EXTERNAL_SERVICE_GAMING_AUTHORIZATION'),
    },
    'el_fiestas': {
        'host': os.getenv('EXTERNAL_SERVICE_EL_FIESTAS_HOST'),
        'people_endpoint': os.getenv('EXTERNAL_SERVICE_EL_FIESTAS_PEOPLE_ENDPOINT'),
        'authorization': os.getenv('EXTERNAL_SERVICE_EL_FIESTAS_AUTHORIZATION'),
    }
}

CONFIG_MQTT = {
    'CREDENTIALS':{
        'USERNAME': os.getenv('MQTT_USERNAME'),
        'PASSWORD': os.getenv('MQTT_PASSWORD'),
        'HOST': os.getenv('MQTT_HOST'),
        'PORT': int(os.getenv('MQTT_PORT')),
        'KEEPALIVE': int(os.getenv('MQTT_KEEPALIVE')),
    },
    'PREFIX': os.getenv('MQTT_PREFIX'),
    'CHANNELS': {
        'tiendita': os.getenv('MQTT_CHANNELS_TIENDITA')
    }
}

CONFIG_UNERGY_SERVICE = {
    'host': os.getenv('UNERGY_SERVICE_HOST'),
    'one_uwatt_to_cop': os.getenv('UNERGY_SERVICE_ONE_UWATT_TO_COP')
}


# ──────────────────────────────────────────
# LOGGING
# All handlers write to stdout so Docker captures them via `docker compose logs`.
# ──────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'default': {
            'format': '[{levelname}] {asctime} {name} — {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'default',
            'stream': 'ext://sys.stdout',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        # Django internals
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        # SQL queries: only in DEBUG mode to avoid noise in production
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'WARNING',
            'propagate': False,
        },
        # Project apps
        'api': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'authentication': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'dashboard': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'store': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'teamapp': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        # Third-party
        'celery': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'celery.task': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}