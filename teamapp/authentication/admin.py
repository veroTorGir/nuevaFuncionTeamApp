from django.contrib import admin
from .models import PermittedCollaboratorEmail


@admin.register(PermittedCollaboratorEmail)
class PermittedCollaboratorEmailAdmin(admin.ModelAdmin):
    search_fields = ('email',)


