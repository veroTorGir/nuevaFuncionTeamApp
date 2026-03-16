from datetime import date

from django.contrib import admin
from django.utils.translation import gettext_lazy as _


class ColaboratorIsActiveListFilter(admin.SimpleListFilter):
    # Human-readable title which will be displayed in the
    # right admin sidebar just above the filter options.
    title = _("Colaboradores activos")

    # Parameter for the filter that will be used in the URL query.
    parameter_name = "user__is_active"

    def lookups(self, request, model_admin):
        """
        Returns a list of tuples. The first element in each
        tuple is the coded value for the option that will
        appear in the URL query. The second element is the
        human-readable name for the option that will appear
        in the right sidebar.
        """
        return [
            ("all", _("Todo")),
            ("active", _("Activo")),
            ("inactive", _("Inactivo"))
        ]

    def choices(self, cl):  # Overwrite this method to prevent the default "All"
        for lookup, title in self.lookup_choices:
            yield {
                'selected': self.value() == lookup,
                'query_string': cl.get_query_string({
                    self.parameter_name: lookup,
                }, []),
                'display': title,
            }


    def queryset(self, request, queryset):
        """
        Returns the filtered queryset based on the value
        provided in the query string and retrievable via
        `self.value()`.
        """
        # Compare the requested value (either '80s' or '90s')
        # to decide how to filter the queryset.
        
        print(self.value())

        if self.value() == "all":
            return queryset.all()

        if self.value() == "active":
            return queryset.filter(
                user__is_active=True
            )
        
        if self.value() == "inactive":
            return queryset.filter(
                user__is_active=False
            )

        return queryset.filter(
            user__is_active=True
        )