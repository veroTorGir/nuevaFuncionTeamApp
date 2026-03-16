from dashboard import models

# Actualizar Areas
area_obj = models.Area.objects.get(
    pk=1
)
area_obj.name = 'Leadership'
area_obj.save()

area_obj = models.Area.objects.get(
    pk=2
)
area_obj.name = 'Backend'
area_obj.save()

area_obj = models.Area.objects.get(
    pk=4
)
area_obj.name = 'IA'
area_obj.save()

area_obj = models.Area.objects.get(
    pk=6
)
area_obj.name = 'Business - Hardware'
area_obj.save()

area_obj = models.Area.objects.get(
    pk=8
)
area_obj.name = 'Marketing'
area_obj.save()


# Creacion de nuevos grupos
area_obj = models.Area.objects.create(
    name='Frontend'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='Product'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='Institutional'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='Retail'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='Cripto'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='Hydrogen - Nuclear'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='Operations'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)

area_obj = models.Area.objects.create(
    name='MCR-e'
)
position_obj = models.Position.objects.create(
    name='Default',
    area_fk=area_obj
)