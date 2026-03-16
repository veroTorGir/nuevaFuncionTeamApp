import requests
from django.conf import settings
import io
import mimetypes
import os
import json
from typing import Optional



def notification(content: str, webhook_name: Optional[str]=None, webhook_url: Optional[str]=None):
    if webhook_name:
        url_webhook = settings.CONFIG_DISCORD['webhook'][webhook_name]
    elif webhook_url:
        url_webhook = webhook_url
    else:
        raise ValueError("A Discord webhook must be provided via webhook_name or webhook_url")

    return requests.post(
        url_webhook,
        {
            'content': content
        }
    )


def notification_with_file(
    content: str,
    *,
    file_path: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    filename: Optional[str] = None,
    webhook_name: Optional[str] = None,
    webhook_url: Optional[str] = None,
):
    """
    Send a Discord webhook message with an optional file attachment.

    Provide either file_path or file_bytes. If both are provided, file_path takes precedence.

    Args:
        content: Message content to send.
        file_path: Path to a file to attach.
        file_bytes: Bytes of a file to attach.
        filename: Optional filename to use for the attachment. If not provided, it's inferred from file_path or defaults to 'attachment.bin'.
        webhook_name: Key in settings.CONFIG_DISCORD['webhook'] to resolve the webhook URL.
        webhook_url: Direct webhook URL.

    Returns:
        requests.Response: The HTTP response from Discord.
    """
    if webhook_name:
        url_webhook = settings.CONFIG_DISCORD['webhook'][webhook_name]
    elif webhook_url:
        url_webhook = webhook_url
    else:
        raise ValueError("A Discord webhook must be provided via webhook_name or webhook_url")

    files = None
    fp_to_close = None
    try:
        if file_path:
            actual_filename = filename or os.path.basename(file_path)
            mime, _ = mimetypes.guess_type(actual_filename)
            fp = open(file_path, 'rb')
            fp_to_close = fp
            files = {'file': (actual_filename, fp, mime or 'application/octet-stream')}
        elif file_bytes is not None:
            actual_filename = filename or 'attachment.bin'
            mime, _ = mimetypes.guess_type(actual_filename)
            fp = io.BytesIO(file_bytes)
            files = {'file': (actual_filename, fp, mime or 'application/octet-stream')}

        data = {'content': content}

        if files:
            return requests.post(url_webhook, data=data, files=files)
        return requests.post(url_webhook, data=data)
    finally:
        if fp_to_close:
            fp_to_close.close()

def _get_bot_token():
    token = settings.CONFIG_DISCORD.get('token')
    if not token:
        raise ValueError("Discord bot token not configured in settings.CONFIG_DISCORD['token']")
    return token

def dm_user(user_id: str, content: str):
    """
    Send a direct message to a Discord user by their user ID using a bot token.
    """
    token = _get_bot_token()
    # Create DM channel
    r = requests.post(
        "https://discord.com/api/v10/users/@me/channels",
        headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
        json={"recipient_id": str(user_id)}
    )
    r.raise_for_status()
    channel_id = r.json()["id"]

    # Send message
    r2 = requests.post(
        f"https://discord.com/api/v10/channels/{channel_id}/messages",
        headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
        json={"content": content}
    )
    return r2

def dm_user_with_file(
    user_id: str,
    content: str,
    *,
    file_path: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    filename: Optional[str] = None,
):
    """
    Send a direct message with a file attachment to a Discord user by ID.
    """
    token = _get_bot_token()
    # Create DM channel
    r = requests.post(
        "https://discord.com/api/v10/users/@me/channels",
        headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
        json={"recipient_id": str(user_id)}
    )
    r.raise_for_status()
    channel_id = r.json()["id"]

    files = None
    fp_to_close2 = None
    try:
        if file_path:
            actual_filename = filename or os.path.basename(file_path)
            mime, _ = mimetypes.guess_type(actual_filename)
            fp2 = open(file_path, 'rb')
            fp_to_close2 = fp2
            files = {'files[0]': (actual_filename, fp2, mime or 'application/octet-stream')}
        elif file_bytes is not None:
            actual_filename = filename or 'attachment.bin'
            mime, _ = mimetypes.guess_type(actual_filename)
            fp2 = io.BytesIO(file_bytes)
            files = {'files[0]': (actual_filename, fp2, mime or 'application/octet-stream')}

        payload = {"content": content}
        if files:
            r2 = requests.post(
                f"https://discord.com/api/v10/channels/{channel_id}/messages",
                headers={"Authorization": f"Bot {token}"},
                data={'payload_json': json.dumps(payload)},
                files=files
            )
        else:
            r2 = requests.post(
                f"https://discord.com/api/v10/channels/{channel_id}/messages",
                headers={"Authorization": f"Bot {token}", "Content-Type": "application/json"},
                json=payload
            )
        return r2
    finally:
        if fp_to_close2:
            fp_to_close2.close()
