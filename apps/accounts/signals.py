from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User

ROLE_GROUPS = {
    "secretary": "Secrétaire",
    "accountant": "Comptable",
}


@receiver(post_save, sender=User)
def assign_role_group(sender, instance, **kwargs):
    """Place automatiquement l'utilisateur dans le groupe de permissions de son rôle."""
    managed = set(ROLE_GROUPS.values())
    current = set(instance.groups.filter(name__in=managed).values_list("name", flat=True))
    wanted = ROLE_GROUPS.get(instance.role)
    if wanted and wanted not in current:
        group = Group.objects.filter(name=wanted).first()
        if group:
            instance.groups.add(group)
    for name in current:
        if name != wanted:
            group = Group.objects.filter(name=name).first()
            if group:
                instance.groups.remove(group)
