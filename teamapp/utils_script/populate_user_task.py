from dashboard import utils, models
from store import models as store_models
from django.contrib.auth.models import User
from django.db.utils import IntegrityError
from trello import TrelloClient

client = TrelloClient(
    api_key='6ce38b5b342ad4cee4437ecd5dfa1442',
    api_secret='62876aaa4d230a898a05cc76b3719fa0730f41417acc1231db1275432e0374db',
    token='8da3cd03bf2ad4c2d3b2d0e5ffead8c64aaa2cc176b4fd8ff4c2634083062dab',
)

tablero = utils.obtener_tablero_por_nombre(client, "Retos Semanales")
listas = tablero.all_lists()

for l in listas:
    if l.closed or l.name == '__Tareas completadas__': continue
    
    try:
        nombre_persona = l.name.split(" - ")[0]
        nombre_usuario = l.name.split(" - ")[1]
        try:
            user = User.objects.get(username=nombre_usuario, first_name=nombre_persona)
        except User.DoesNotExist:
            user = User.objects.create(username=nombre_usuario, first_name=nombre_persona, email=f"{nombre_usuario}@unergy.io")
            user.set_password('#trello.solenium*')
            user.is_staff = True
            user.save()

        try:
            colaborator = models.Colaborator.objects.get(user=user)
        except models.Colaborator.DoesNotExist:
            colaborator = models.Colaborator.objects.create(user=user)

        store_models.Balance.objects.get_or_create(colaborator=colaborator)
        
        task = models.Task.objects.create(
            colaborator=colaborator
        )
    except IntegrityError:
        print(f"Ya existe: {l.name}")
    except IndexError:
        print(f"Error: {l.name}")


