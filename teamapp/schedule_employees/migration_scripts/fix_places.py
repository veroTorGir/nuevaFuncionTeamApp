from schedule_employees.migration_scripts.map_seating import get_user_seating_map
from django.contrib.auth.models import User
from dashboard.models import Place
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

def fix_places():
    users = User.objects.filter(is_active=True)
    print(f"[fix_places] Loaded {users.count()} active users")

    csv_path = "./schedule_employees/migration_scripts/Puestos oficina - 05012026.csv"
    print(f"[fix_places] Reading seating CSV: {csv_path}")
    seating_map = get_user_seating_map(csv_path)
    print(f"[fix_places] Seating map contains {len(seating_map)} users")

    processed = 0
    updated = 0
    skipped_no_collaborator = 0
    skipped_no_match = 0

    for user in users:
        processed += 1
        user_rooms = seating_map.get(user.id, [])
        user_seating_places = set(user_rooms)

        if not user_seating_places:
            print(f" - User {user.id} {user.get_full_name()} has no seats in CSV")

        matched_place_id = None
        matched_rooms = set()

        for key, value in map_places.items():
            intersection = user_seating_places & value
            if intersection:
                matched_place_id = key
                matched_rooms = intersection
                print(f" - User {user.id} {user.get_full_name()} matched place_id={key} by rooms: {', '.join(sorted(intersection))}")

        if matched_place_id is None:
            skipped_no_match += 1
            continue


        if not hasattr(user, 'colaborator'):
            skipped_no_collaborator += 1
            print(f"   -> Skipping user {user.id} {user.get_full_name()} (no colaborator profile)")
            continue


        colaborator = user.colaborator


        previous_place_id = getattr(colaborator.place, "id", None)
        previous_place_name = getattr(colaborator.place, "name", None)
        # place = Place.objects.get(id=matched_place_id)
        colaborator.schedule_user = True

        # if previous_place_id == place.id:
        #     print(f"   -> No change for user {user.id} (already at place {place.id} - {place.name})")
        # else:
        #     print(f"   -> Updating user {user.id} from place {previous_place_id} ({previous_place_name}) to {place.id} ({place.name})")

        # colaborator.place = place
        colaborator.save()
        updated += 1

    print(f"[fix_places] Done. Processed: {processed}, Updated: {updated}, No collaborator: {skipped_no_collaborator}, No match: {skipped_no_match}")
