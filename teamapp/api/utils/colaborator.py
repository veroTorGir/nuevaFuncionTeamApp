import json
import paho.mqtt.publish as publish
import pyotp
import requests
import socket
from api.utils import discord as utils_discord
from dashboard import models as dashboard_models
from django.conf import settings
from store import models as store_models


def __one_uwatt_to_cop(from_code: str, amount_from: int=0):
    # Pasar 1 uWatt a COP
    host = settings.CONFIG_UNERGY_SERVICE['host']
    endpoint = '/api/blockchain/currency_swap/last/'
    params = {
        'currency_from': from_code,
        'currency_to': 'COP'
    }

    response = requests.get(f'{host}{endpoint}', params=params)
    payload = json.loads(response.content.decode(response.encoding))
    
    # Si la API responde se toma el valor entregado, de lo contrario se toma uno por defecto
    # NOTE: Decimales manejados por TEAMAPP
    decimals = int(settings.CONFIG_CURRENCY['local']['decimal'])

    if payload:
        exchange_rate_raw = float(payload['exchange_rate_raw'])

    else:
        exchange_rate_raw = float(settings.CONFIG_UNERGY_SERVICE['one_uwatt_to_cop'])
        
    # Se multiplica por la precisión (decimals) de la moneda en la que se quiere dejar el monto
    amount_to = round(amount_from * exchange_rate_raw * (10 ** decimals))
    
    return amount_to


def recharge_balance(colaborator_obj, currency_code: str='COP', amount: int=0, transaction_hash: str=None):
    
    # Validar si la recarga se va a hacer con COP o uWatts
    # Si se hace con COP no se hace nada
    if currency_code == 'COP':
        value = amount
    elif currency_code == 'uWatt':
        # Pasar cantidad de uWatts a COP
        value = __one_uwatt_to_cop(
            from_code=currency_code,
            amount_from=amount
        )
    else:
        raise NotImplemented("Currency not available")

    balance_obj = store_models.Balance.objects.get(colaborator=colaborator_obj)

    # Buscar si ya existe una transacción con el mismo hash
    if transaction_hash:
        balance_transaction_obj = store_models.BalanceTransaction.objects.filter(
            balance=balance_obj,
            transaction_hash=transaction_hash
        ).first()

        if balance_transaction_obj:
            return balance_obj, balance_transaction_obj


    # Si no existe la transacción, se crea una nueva y se actualiza el balance
    balance_transaction_obj = store_models.BalanceTransaction.objects.create(
        balance=balance_obj,
        type=store_models.BalanceTransaction.TP_RECHARGE,
        value=value,
        transaction_hash=transaction_hash
    )

    balance_obj.value += value
    balance_obj.save()

    return balance_obj, balance_transaction_obj


# UWattEvent prossesing
def uwatt_event_processing(uwatt_event_obj):
    for tx_info in uwatt_event_obj.event['activity']:
        
        # DOC: https://www.alchemy.com/overviews/what-is-a-reorg
        # Si esta removido, no hacer nada porque no es una transacción válida o fue eliminada de la cadena
        logs = tx_info.get('log')
        if logs:
            if logs.get('removed'): # Es removed=true cuando la transacción fue eliminada de la cadena "reorg"
                continue

        # Validar que sea el uWatt
        symbol_validation = tx_info.get('asset') == settings.CONFIG_CURRENCY['alternate']['symbol']
        if not symbol_validation:
            continue
        
        # Validar que la dirección del uWatts sea la esperada
        address_validation = tx_info['rawContract']['address'].lower() == settings.CONFIG_CURRENCY['alternate']['address'].lower()
        if not address_validation:
            continue

        try:
            colaborator_obj = dashboard_models.Colaborator.objects.get(
                public_key__icontains=tx_info['fromAddress']
            )
            balance_obj, balance_transaction_obj = recharge_balance(
                colaborator_obj=colaborator_obj,
                currency_code=tx_info['asset'],
                amount=tx_info['value'],
                transaction_hash=tx_info['hash']
            )
            uwatt_event_obj.set_proccessed(True)

            # Notificar en Discord
            discord_tag = f"<@{balance_obj.colaborator.discord_id}>" or balance_obj.colaborator.user.get_full_name()
            content = f'{discord_tag} ahora tiene ${balance_obj.value/100:,.2f}'

        except dashboard_models.Colaborator.DoesNotExist:
            content = f":chains: :octagonal_sign: No se encuentra a un colaborador con la dirección {tx_info['fromAddress']}"
            # Agregar pk del UWattEvent para que se pueda procesar manualmente
            content += f"\n\n**ID**"
            content += f"\n- {uwatt_event_obj.pk}"
            # Agregar hash de la transacción para que se pueda verificar en el explorador de bloques
            content += f"\n**Hash**"
            content += f"\n- {tx_info['hash']}"
            # Agregar dirección de la transacción para que se pueda verificar en el explorador de bloques
            content += f"\n**Dirección**"
            content += f"\n- {tx_info['fromAddress']}"
            # Agregar valor de la transacción
            content += f"\n**Valor**"
            content += f"\n- {tx_info['value']}"
            # Agregar dirección del contrato
            content += f"\n**Contrato**"
            content += f"\n- {tx_info['rawContract']['address']}"



        utils_discord.notification(
            content,
            webhook_name='tiendita'
        )

    return uwatt_event_obj


def generate_totp_key():
    # Generar llave secreta para TOTP
    totp_key = pyotp.random_base32()
    return totp_key


def open_door(colaborator_obj, door_obj):
    
    MQTT_USERNAME = settings.CONFIG_MQTT['CREDENTIALS']['USERNAME']
    MQTT_PASSWORD = settings.CONFIG_MQTT['CREDENTIALS']['PASSWORD']


    host = door_obj.mqtt_host
    port = door_obj.mqtt_port
    prefix = door_obj.mqtt_prefix

    channel_topic = door_obj.mqtt_channel

    # generar TOTP
    totp = pyotp.TOTP(
        door_obj.totp_key,
        digits=door_obj.totp_digits,
        interval=door_obj.totp_interval
    )
    otp_code = totp.now()
    command = "open"
    payload = f"{otp_code},{command}"

    try:
        publish.single(f"{prefix}{channel_topic}", payload, hostname=host, port=port, auth={'username': MQTT_USERNAME, 'password': MQTT_PASSWORD})

        # Registrar apertura de puerta en algún modelo de la DB
        dashboard_models.DoorOpenEvent.objects.create(
            colaborator=colaborator_obj,
            door=door_obj,
            # TODO: Registrar si se logró abrir la puerta o no
            # status=dashboard_models.DoorOpenEvent.ST_OPENED
        )

    except (socket.gaierror, socket.timeout):
        print("Error al enviar por MQTT")
    except Exception as e:
        print(f"Error desconocido al enviar por MQTT: {str(e)}")
