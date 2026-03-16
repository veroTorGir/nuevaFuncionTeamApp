from dashboard import models

def run():
    map_places = {
        1: set([
            "Taller Quoia",
            "Quoia Lab",
            "Anterior Quoia Lab",
            "Anterior Quoia AC",
            "Hamaca",
            "Zentrack",
            "Sala de reuniones",
            "Solenium",
            "Sala",
            "Sala antes ping pong",
            "Minigranjas Solenium",
            "Unergy TV",
            "Unergy",
            "SunFactory",
            "Sun",
            "Minigranjas",
        ]),
        2:set([
            "Unergy - Bog",
            "Solenium - Bog",
            "Quoia - Bog",
            "Zentrack - Bog",
            "Pwatt - Bog",
        ]),
        3:set([
            "Valledupar"
        ]),
        4:set([
            "Bucaramanga"
        ])
    }
    places = models.ScheduleRoom.objects.all()
    for room in places:
        for place_id, names in map_places.items():
            if room.name in names:
                print(f"Updating place {room.id} {room.name} to have place_id={place_id}")
                room.place_id = place_id
                room.save()
                break