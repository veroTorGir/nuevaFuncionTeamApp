import random
from api import serializers
from dashboard import models
from dataclasses import dataclass, field
from django.db.models import QuerySet
from typing import List, Dict, Set, Tuple


@dataclass
class Room:
    id: int
    name: str
    capacity: int
    company_groups: Set[str] = field(default_factory=set)  # Empresas actualmente en la sala
    team_groups: Set[str] = field(default_factory=set)     # Equipos actualmente en la sala
    collaborators: List[Dict] = field(default_factory=list)

    @staticmethod
    def _extract_identifiers(items: List[Dict]) -> Set[str]:
        """Extrae identificadores únicos de una lista de diccionarios."""
        return {str(item.get('id', item.get('name', ''))) for item in items}

    def add_collaborator(self, collaborator: Dict) -> bool:
        """Añade un colaborador a la sala si hay espacio."""
        if len(self.collaborators) >= self.capacity:
            return False
        
        self.collaborators.append(collaborator)
        self.company_groups.update(self._extract_identifiers(collaborator['company']))
        self.team_groups.update(self._extract_identifiers(collaborator['position']))
        return True

    def remove_collaborator(self, collaborator: Dict) -> bool:
        """Remueve un colaborador de la sala y actualiza los grupos."""
        if collaborator not in self.collaborators:
            return False
        
        self.collaborators.remove(collaborator)
        # Recalcular grupos
        self.company_groups.clear()
        self.team_groups.clear()
        for c in self.collaborators:
            self.company_groups.update(self._extract_identifiers(c['company']))
            self.team_groups.update(self._extract_identifiers(c['position']))
        return True

    def get_compatibility_score(self, collaborator: Dict) -> float:
        """
        Calcula un puntaje de compatibilidad para un colaborador con esta sala.
        Retorna un valor entre 0 y 1, donde 1 es la mejor compatibilidad.
        """
        if len(self.collaborators) >= self.capacity:
            return 0.0
        if self.name not in collaborator['rooms']:
            return 0.0

        score = 0.0
        # Base score por disponibilidad
        score += 0.3

        # Bonus por empresa compartida
        collab_companies = self._extract_identifiers(collaborator['company'])
        if any(company_id in self.company_groups for company_id in collab_companies):
            score += 0.4

        # Bonus por equipo compartido
        collab_teams = self._extract_identifiers(collaborator['position'])
        if any(team_id in self.team_groups for team_id in collab_teams):
            score += 0.3

        return score


class StableScheduleModule:
    def __init__(self):
        self.rooms_by_day: Dict[str, List[Room]] = {}
        self.collaborators: List[Dict] = []
        self.days = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

    def _initialize_rooms(self, room_queryset: QuerySet):
        """Inicializa las salas para cada día de la semana."""
        room_data = serializers.ScheduleRoom(room_queryset, many=True).data
        for day in self.days:
            self.rooms_by_day[day] = [
                Room(
                    id=room['id'],
                    name=room['name'],
                    capacity=room['capacity']
                ) for room in room_data
            ]

    def _calculate_preferences(self, collaborator: Dict, day: str) -> List[Tuple[float, Room]]:
        """Calcula las preferencias de un colaborador para las salas de un día específico."""
        preferences = []
        for room in self.rooms_by_day[day]:
            score = room.get_compatibility_score(collaborator)
            if score > 0:
                preferences.append((score, room))
        
        return sorted(preferences, key=lambda x: x[0], reverse=True)

    def _optimize_assignment(self, day: str):
        """Optimiza las asignaciones de un día específico."""
        rooms = self.rooms_by_day[day]
        changed = True
        while changed:
            changed = False
            for room1 in rooms:
                for room2 in rooms:
                    if room1 == room2:
                        continue
                    
                    # Intentar intercambiar colaboradores si mejora la compatibilidad general
                    for c1 in room1.collaborators[:]:
                        for c2 in room2.collaborators[:]:
                            score_before = (
                                room1.get_compatibility_score(c1) +
                                room2.get_compatibility_score(c2)
                            )
                            score_after = (
                                room1.get_compatibility_score(c2) +
                                room2.get_compatibility_score(c1)
                            )
                            
                            if score_after > score_before:
                                room1.remove_collaborator(c1)
                                room2.remove_collaborator(c2)
                                room1.add_collaborator(c2)
                                room2.add_collaborator(c1)
                                changed = True

    def make(self):
        """
        Genera el horario usando el algoritmo de emparejamiento estable.
        """
        # Obtener colaboradores activos y salas disponibles
        collaborator_query = models.Colaborator.objects.filter(
            user__is_active=True
        ).exclude(
            position__isnull=True
        ).exclude(
            total_rooms=1,
            rooms__name='Virtual'
        ).exclude(
            number_of_days=0
        ).exclude(
            rooms=None
        ).exclude(
            monday=False,
            tuesday=False,
            wednesday=False,
            thursday=False,
            friday=False,
            saturday=False,
            sunday=False
        )

        room_query = models.ScheduleRoom.objects.filter(
            available=True
        ).exclude(
            name='Virtual'
        )

        # Inicializar datos
        self._initialize_rooms(room_query)
        self.collaborators = serializers.Colaborator(collaborator_query, many=True).data

        # Ordenar colaboradores por restricciones
        # Priorizar los que tienen menos opciones de salas y más días disponibles
        self.collaborators.sort(key=lambda x: (
            x['priorized'],
            -len(x['rooms']),
            -len(x['day_to_office'])
        ), reverse=True)


        # Primera fase: Asignación inicial
        for collaborator in self.collaborators:
            days_needed = collaborator['number_of_days']
            available_days = collaborator['day_to_office'].copy()
            random.shuffle(available_days)  # Aleatorizar para evitar sesgos

            days_assigned = 0
            for day in available_days:
                if days_assigned >= days_needed:
                    break

                preferences = self._calculate_preferences(collaborator, day)
                for _, room in preferences:
                    if room.add_collaborator(collaborator):
                        days_assigned += 1
                        break

        # Segunda fase: Optimización
        for day in self.days:
            self._optimize_assignment(day)

        # Convertir resultado al formato esperado
        result = {day: [] for day in self.days}
        for day in self.days:
            for room in self.rooms_by_day[day]:
                room_data = {
                    'id': room.id,
                    'name': room.name,
                    'capacity': room.capacity,
                    'colaborators': room.collaborators
                }
                result[day].append(room_data)

        return result, self.collaborators
