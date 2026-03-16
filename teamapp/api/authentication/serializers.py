from rest_framework import serializers


class DiscordMakeUrl(serializers.Serializer):
    state = serializers.CharField(
        default="colaborator",
        help_text="Optional state parameter to set a role. Default is 'colaborator'."
    )

