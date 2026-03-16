"""Module for collaborator role authentication.
Provides functions to manage collaborator roles and permissions.

    Functions:
        - verify_collaborator_email: Verifies if an email is permitted for collaborator registration.
        - create: Creates a new collaborator role.
        - delete: Deletes an existing collaborator role.
        - update: Updates an existing collaborator role.
"""
from authentication import models as authentication_models
from dashboard import models as dashboard_models
from django.contrib.auth import models as auth_models


def verify_collaborator_email(email: str) -> bool:
    """
    Verifies if the given email is permitted for collaborator registration.

    Args:
        email (str): The email address to verify.

    Returns:
        bool: True if the email is permitted, False otherwise.
    """
    company_query = dashboard_models.Company.objects.all()

    # Por defecto se permite cualquier email con dominio asociado a la pagina web de la compañia
    permitted_domains = list(company_query.values_list('web_page', flat=True))
    domain = email.split('@')[-1]
    is_in_domain_of_web_page = list(filter(lambda web_page: web_page.find(domain) != -1, permitted_domains))
    if is_in_domain_of_web_page:
        return True


    # Verifica si el email está en la lista de correos permitidos
    try:
        authentication_models.PermittedCollaboratorEmail.objects.get(email=email)
        return True
    except authentication_models.PermittedCollaboratorEmail.DoesNotExist:
        # Verificar si el email tiene un Colaborator asociado (caso de usuarios ya registrados)
        try:
            dashboard_models.Colaborator.objects.get(user__email=email)
            return True
        except dashboard_models.Colaborator.DoesNotExist:
            return False


def assign_collaborator_rol(user):
    """
    Assigns the collaborator role to the given user.

    Args:
        user (User): The user to assign the collaborator role to.
    """
    collaborator_group, created = auth_models.Group.objects.get_or_create(name='colaborator')
    user.groups.add(collaborator_group)
    user.save()

    