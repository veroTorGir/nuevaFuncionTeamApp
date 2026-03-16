import requests
from django.conf import settings



def discord_notification(content):
    url_webhook = settings.CONFIG_DISCORD['webhook']['tiendita']

    requests.post(
        url_webhook,
        {
            'content': content
        }
    )

