from django.db import models


# Create a model to register permitted emailes for collaborator roles
class PermittedCollaboratorEmail(models.Model):
    email = models.EmailField(
        unique=True,
        help_text="Email address permitted to register as a collaborator."
    )

    def __str__(self):
        return self.email

    class Meta:
        verbose_name = "Permitted Collaborator Email"
        verbose_name_plural = "Permitted Collaborator Emails"
        # register in /admin/auth/ app
        ordering = ['email']


