def school(request):
    from .models import School

    try:
        return {"school": School.get()}
    except Exception:  # base non migrée
        return {"school": None}
