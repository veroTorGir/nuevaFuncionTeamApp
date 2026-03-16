from django.core.management.base import BaseCommand
from dashboard import models as dashboard_models
from dashboard import utils as dashboard_utils


class Command(BaseCommand):
    help = 'Create default schedule for collaborators'

    def add_arguments(self, parser):
        parser.add_argument(
            '--colaborator-id',
            type=int,
            nargs='+',
            help='Specific collaborator IDs to create schedules for'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Create schedules for all active collaborators'
        )

    def handle(self, *args, **options):
        colaborator_ids = options.get('colaborator_id')
        create_all = options.get('all')

        if not create_all and not colaborator_ids:
            self.stdout.write(
                self.style.ERROR(
                    'You must specify either --all or --colaborator-id'
                )
            )
            return

        # Build queryset
        if create_all:
            colaborator_query = dashboard_models.Colaborator.objects.filter(
                user__is_active=True
            )
        else:
            colaborator_query = dashboard_models.Colaborator.objects.filter(
                id__in=colaborator_ids,
                user__is_active=True
            )

        if not colaborator_query.exists():
            self.stdout.write(
                self.style.WARNING('No active collaborators found')
            )
            return

        # Create schedules
        schedule_created = self.create_default_schedule(colaborator_query)

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created schedules for {len(schedule_created)} collaborators'
            )
        )

    def create_default_schedule(self, colaborator_query):
        """
        Create default schedule for selected collaborators.
        """
        schedule_created = []
        total_colaborators = colaborator_query.count()
        
        self.stdout.write(
            f"Creating schedules for {total_colaborators} collaborators..."
        )
        
        for index, colaborator_obj in enumerate(colaborator_query, start=1):
            try:
                document = dashboard_utils.create_schedule_document_mock(colaborator_obj)
                schedule_query = dashboard_utils.schedule_structure([colaborator_obj], document)
                schedule_created.append(colaborator_obj.user.get_full_name())
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✓ Created schedule for {colaborator_obj.user.get_full_name()} ({index}/{total_colaborators})"
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f"✗ Failed to create schedule for {colaborator_obj.user.get_full_name()}: {str(e)}"
                    )
                )

        return schedule_created
