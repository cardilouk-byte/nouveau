from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, get_object_or_404
from .models import Eleve

@login_required
def liste(request):
    q = request.GET.get("q", "")
    eleves = Eleve.objects.all()
    if q:
        eleves = eleves.filter(Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(matricule__icontains=q))
    return render(request, "eleves/liste.html", {"eleves": eleves, "q": q})

@login_required
def detail(request, pk):
    eleve = get_object_or_404(Eleve, pk=pk)
    return render(request, "eleves/detail.html", {"eleve": eleve})
