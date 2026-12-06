def notifs_non_li(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"nb_notifs": 0}
    return {"nb_notifs": request.user.notifications.filter(lu=False).count()}
