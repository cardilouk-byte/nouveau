from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from .models import JournalAudit


@staff_member_required
def journal(request):
    journal_ = JournalAudit.objects.all()
    q = request.GET.get("q", "")
    if q:
        journal_ = journal_.filter(objet__icontains=q) | journal_.filter(action__icontains=q)
    return render(request, "panel/audit.html", {
        "journal": journal_[:300], "q": q, "page_active": "audit",
    })
