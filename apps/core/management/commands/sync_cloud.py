import json
import os
import urllib.request
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

STATE = Path("sync_state.json")


class Command(BaseCommand):
    help = "Envoie vers le cloud les présences et notes modifiées depuis la dernière synchronisation."

    def handle(self, *args, **opts):
        url = os.environ.get("CLOUD_SYNC_URL", "").rstrip("/")
        token = os.environ.get("CLOUD_SYNC_TOKEN", "")
        if not url or not token:
            raise CommandError("Définissez CLOUD_SYNC_URL et CLOUD_SYNC_TOKEN dans l'environnement.")
        from apps.attendance.models import Attendance
        from apps.attendance.serializers import AttendanceSerializer
        from apps.grading.models import Grade
        from apps.grading.serializers import GradeSerializer

        state = json.loads(STATE.read_text()) if STATE.exists() else {}
        since = state.get("last_push")
        started = timezone.now()
        changes = []
        for name, model, ser in (("attendance", Attendance, AttendanceSerializer), ("grades", Grade, GradeSerializer)):
            qs = model.objects.all()
            if since:
                qs = qs.filter(updated_at__gt=since)
            for obj in qs:
                changes.append({"model": name, "client_updated_at": obj.updated_at.isoformat(), "record": json.loads(json.dumps(ser(obj).data, default=str))})
        if not changes:
            self.stdout.write("Rien à synchroniser.")
            return
        req = urllib.request.Request(
            f"{url}/api/sync/push/", data=json.dumps({"changes": changes}, default=str).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Token {token}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
        except Exception as exc:
            raise CommandError(f"Synchronisation impossible (connexion ?) : {exc}")
        STATE.write_text(json.dumps({"last_push": started.isoformat()}))
        self.stdout.write(self.style.SUCCESS(
            f"{len(result['applied'])} appliqués, {len(result['conflicts'])} conflits, {len(result['errors'])} erreurs"))
