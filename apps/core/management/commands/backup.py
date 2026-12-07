import gzip
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Sauvegarde compressée de la base (JSON .gz). Restauration : manage.py loaddata <fichier>.json.gz"

    def add_arguments(self, parser):
        parser.add_argument("--dir", default="backups", help="Dossier de destination")
        parser.add_argument("--keep", type=int, default=14, help="Nombre de sauvegardes à conserver")

    def handle(self, *args, **opts):
        out_dir = Path(opts["dir"])
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = timezone.now().strftime("%Y%m%d-%H%M%S")
        path = out_dir / f"smartschool-{stamp}.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            call_command(
                "dumpdata",
                exclude=["contenttypes", "auth.permission", "sessions", "admin.logentry"],
                stdout=fh,
            )
        backups = sorted(out_dir.glob("smartschool-*.json.gz"))
        for old in backups[: max(0, len(backups) - opts["keep"])]:
            old.unlink()
        self.stdout.write(self.style.SUCCESS(f"Sauvegarde créée : {path}"))
