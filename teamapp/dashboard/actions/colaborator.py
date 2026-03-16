import requests
from dashboard import (
    models as dashboard_models,
    serializers as colaborator_serializers,
    utils as dashboard_utils
)
from django.conf import settings
from django.contrib import messages



def publish_colaborator_to_gaming_service(self, request, queryset):
    host = settings.CONFIG_EXTERNAL_SERVICE['gaming']['host']
    endpoint = settings.CONFIG_EXTERNAL_SERVICE['gaming']['people_endpoint']
    url = host.rstrip("/") + "/" + endpoint.lstrip("/")

    authorization = settings.CONFIG_EXTERNAL_SERVICE['gaming']['authorization']
    headers = {
        'Authorization': authorization,
        'Content-Type': 'application/json',
    }
    
    colaborator_serialized = colaborator_serializers.Colaborator(queryset, many=True)
    colaborators_publication = []
    for colaborator in colaborator_serialized.data:
        payload = colaborator

        # NOTE: Eliminar doors del payload porque tiene UUID y no se puede serializar
        payload.pop('doors', None)

        response_raw = requests.post(url, headers=headers, json=payload)
        if response_raw.status_code != 200:
            # the response may be a json or a text
            try:
                response = response_raw.json()
            except:
                response = response_raw.text
                # response is long, so we only show the first 100 characters
                response = response[:100]
            
            colaborators_publication.append({
                'colaborator': colaborator.get('discord_id'),
                'response': response
            })
        else:
            colaborator_obj = self.get_object(request, colaborator.get('id'))
            colaborator_obj.in_game_service = True
            colaborator_obj.save()
    
    if colaborators_publication:
        return self.message_user(request, colaborators_publication, level=messages.WARNING)
    else:
        return self.message_user(request, 'Colaboradores publicados con éxito', level=messages.SUCCESS)


def publish_colaborator_to_el_fiestas_service(self, request, queryset):
    host = settings.CONFIG_EXTERNAL_SERVICE['el_fiestas']['host']
    endpoint = settings.CONFIG_EXTERNAL_SERVICE['el_fiestas']['people_endpoint']
    url = host.rstrip("/") + "/" + endpoint.lstrip("/")

    authorization = settings.CONFIG_EXTERNAL_SERVICE['el_fiestas']['authorization']
    headers = {
        'Authorization': authorization,
        'Content-Type': 'application/json',
    }
    
    colaborator_serialized = colaborator_serializers.Colaborator(queryset, many=True)
    colaborators_publication = []
    for colaborator in colaborator_serialized.data:
        payload = colaborator

        # NOTE: Eliminar doors del payload porque tiene UUID y no se puede serializar
        payload.pop('doors', None)

        response_raw = requests.post(url, headers=headers, json=payload)
        if response_raw.status_code != 200:
            # the response may be a json or a text
            try:
                response = response_raw.json()
            except:
                response = response_raw.text
                # response is long, so we only show the first 100 characters
                response = response[:100]
            
            colaborators_publication.append({
                'colaborator': colaborator.get('discord_id'),
                'response': response
            })
        else:
            colaborator_obj = self.get_object(request, colaborator.get('id'))
            colaborator_obj.in_el_fiestas_service = True
            colaborator_obj.save()
    
    if colaborators_publication:
        return self.message_user(request, colaborators_publication, level=messages.WARNING)
    else:
        return self.message_user(request, 'Colaboradores publicados con éxito', level=messages.SUCCESS)


def create_default_schedule(self, request, colaborator_query):
    """
    Create default schedule for selected collaborators.
    """

    if colaborator_query.count() == 0:
        return self.message_user(request, 'No hay colaboradores seleccionados', level=messages.WARNING)

    schedule_created = []
    for colaborator_obj in colaborator_query:
        document = dashboard_utils.create_schedule_document_mock(colaborator_obj)
        schedule_query = dashboard_utils.schedule_structure([colaborator_obj], document)
        schedule_created.append(colaborator_obj.user.get_full_name())

    return self.message_user(request, schedule_created)


