from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

# groupe -> {app_label: actions autorisées}
ALL = ("add", "change", "delete", "view")
READ = ("view",)
GROUPS = {
    "Secrétaire": {
        "academics": ALL, "students": ALL, "attendance": ALL,
        "grading": READ, "core": READ,
    },
    "Comptable": {"finance": ALL, "students": READ},
}


class Command(BaseCommand):
    help = "Crée les groupes de permissions du back-office (secrétaire, comptable)."

    def handle(self, *args, **options):
        for name, apps in GROUPS.items():
            group, _ = Group.objects.get_or_create(name=name)
            perms = []
            for app_label, actions in apps.items():
                for act in actions:
                    perms += list(
                        Permission.objects.filter(
                            content_type__app_label=app_label, codename__startswith=f"{act}_"
                        )
                    )
            group.permissions.set(perms)
            self.stdout.write(self.style.SUCCESS(f"Groupe « {name} » : {len(perms)} permissions"))
        from apps.accounts.models import User
        for u in User.objects.filter(role__in=["secretary", "accountant"]):
            u.save()  # relance l'affectation des groupes
