from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from .models import Notification


@login_required
def liste(request):
    notifs = Notification.objects.filter(destinataire=request.user)
    return render(request, "notifications/liste.html", {"notifs": notifs})


@login_required
def marke_lu(request, pk):
    notif = get_object_or_404(Notification, pk=pk, destinataire=request.user)
    notif.lu = True
    notif.save()
    if notif.url:
        return redirect(notif.url)
    return redirect("notifications:liste")
