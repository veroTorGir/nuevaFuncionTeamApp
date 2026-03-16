# chat/consumers.py
import json
from channels.db import DatabaseSyncToAsync
from channels.generic.websocket import AsyncWebsocketConsumer
from datetime import datetime
from dashboard import models, utils, serializers as dashboard_serializers
from . import serializers


class Restaurant(AsyncWebsocketConsumer):

    def connect_sync(self):
        user_id = self.user.id
        accept = user_id

        # Admin user can receive data of all colaborators
        group_query = self.user.groups.filter(name='colaborator')
        if group_query.exists():
            colaborator_obj = self.user.colaborator
            schedule_day_obj = utils.get_schedule_day(colaborator_obj)
            if schedule_day_obj:
                serializer = dashboard_serializers.ScheduleDay(schedule_day_obj)
                data = serializer.data
            else:
                data = {}
        else:
            data = {}

        context = {
            'initial': True,
            'message_type': '100',
            'data': data,
            'errors': {}
        }
        return accept, context


    async def connect(self):
        self.user = self.scope['user']
        self.group_layer = "restarurant_gl" # gl: group_layer

        accept, context = await DatabaseSyncToAsync(self.connect_sync)()
        if accept:
            # Join room group
            await self.channel_layer.group_add(
                self.group_layer,
                self.channel_name
            )

            await self.accept()
            await self.send(text_data=json.dumps(context))
        # else:
        #     self.close(code=403)


    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_layer,
            self.channel_name
        )


    def receive_sync(self, data):
        date_now = datetime.now()

        try:
            schedule_day_obj = models.ScheduleDay.objects.get(pk=data.get('id'))
            serializer_in = serializers.ScheduleDay(
                schedule_day_obj,
                partial=True,
                data=data,
                context={
                    'user': self.user,
                    'date_now': date_now
                }
            )
            if serializer_in.is_valid():
                
                serializer_in.save()

                return True, {
                    'initial': False,
                    'message_type': '100',
                    'data': serializer_in.data,
                    'errors': {}
                }

            return False, {
                'initial': False,
                'message_type': '100',
                'data': {},
                'errors': serializer_in.errors
            }

        except models.ScheduleDay.DoesNotExist:
            return False, {
                'initial': False,
                'message_type': '100',
                'data': {},
                'errors': {
                    'id': ['schedule day does not exists']
                }
            }
        

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)

        broadcast, context = await DatabaseSyncToAsync(self.receive_sync)(text_data_json)

        if broadcast:
            # TODO: Enviar mensaje a todo el mundo que esté conectado, identificando el usuario
            await self.channel_layer.group_send(
                self.group_layer,
                {
                    'type': 'broadcast_message',
                    'context': context
                }
            )
        else:
            await self.send(text_data=json.dumps(context))

    
    async def broadcast_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps(event['context']))
