from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from eleves.models import Eleve
from carnet.models import Carnet, Ecole

@login_required
def dashboard(request):
    ctx = {
        "nb_eleves": Eleve.objects.count(),
        "nb_carnets": Carnet.objects.count(),
        "ecole": Ecole.objects.first(),
    }
    return render(request, "dashboard.html", ctx)
