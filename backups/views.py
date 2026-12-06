import io
import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core import serializers
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404, redirect, render

from audit.services import tracer
from .models import DesignBackup, SystemBackup


@staff_member_required
def design_backups(request):
    if request.method == "POST":
        if request.POST.get("action") == "creer":
            b = DesignBackup.capturer(request.user,
                                      nom=request.POST.get("nom", ""),
                                      version=request.POST.get("version", "v1.0"))
            tracer(request.user, "CREE_DESIGN_BACKUP", b.nom)
            messages.success(request, "Design backup kreye: " + b.nom)
        elif request.POST.get("action") == "restaurer":
            b = get_object_or_404(DesignBackup, pk=request.POST.get("backup"))
            b.restaurer(request.user)
            messages.success(request, "Design la restaure depi " + b.nom + ".")
        return redirect("backups:design")
    return render(request, "panel/backups_design.html", {
        "backups": DesignBackup.objects.all(), "page_active": "backups_design",
    })


@staff_member_required
def system_backups(request):
    if request.method == "POST" and request.POST.get("action") == "creer":
        # Dump tout done akademik yo (elèv, carnet, peman, nòt...)
        flux = io.StringIO()
        from django.contrib.auth import get_user_model
        models_dump = [
            ("eleves", "Eleve"), ("carnet", "Ecole"), ("carnet", "Carnet"),
            ("carnet", "PageCarnet"), ("finances", "Paiement"), ("finances", "FraisAnnee"),
            ("notifications", "Notification"), ("audit", "JournalAudit"),
        ]
        data = []
        for app_label, model in models_dump:
            try:
                data += json.loads(serializers.serialize("json",
                    serializers.serialize.__self__ if False else _qs(app_label, model)))
            except Exception:
                pass
        contenu = json.dumps(data, indent=1)
        b = SystemBackup.objects.create(
            nom=request.POST.get("nom", "System backup"),
            taille_octets=len(contenu), cree_par=request.user)
        b.fichier.save("backup_" + str(b.pk) + ".json", ContentFile(contenu.encode("utf-8")))
        tracer(request.user, "CREE_SYSTEM_BACKUP", b.nom, str(b.taille_octets) + " octets")
        messages.success(request, "System backup kreye (" + str(b.taille_octets) + " octets).")
        return redirect("backups:system")
    return render(request, "panel/backups_system.html", {
        "backups": SystemBackup.objects.all(), "page_active": "backups_system",
    })


def _qs(app_label, model_name):
    from django.apps import apps
    return apps.get_model(app_label, model_name).objects.all()
