"""Traçabilité automatique des opérations importantes (création / modification / suppression)."""
import threading

from django.db.models.signals import post_delete, post_save, pre_save

_state = threading.local()


def set_context(user=None, ip=None, reason=""):
    _state.user = user
    _state.ip = ip
    _state.reason = reason or ""


def get_context():
    return (
        getattr(_state, "user", None),
        getattr(_state, "ip", None),
        getattr(_state, "reason", ""),
    )


def _snapshot(instance, fields=None):
    data = {}
    for f in instance._meta.concrete_fields:
        if fields and f.name not in fields:
            continue
        value = getattr(instance, f.attname)
        data[f.name] = None if value is None else str(value)
    return data


def log(action, instance, old=None, new=None):
    from .models import AuditLog

    user, ip, reason = get_context()
    if user is not None and not getattr(user, "is_authenticated", False):
        user = None
    AuditLog.objects.create(
        user=user,
        username=getattr(user, "username", "") if user else "système",
        role=getattr(user, "role", "") if user else "",
        action=action,
        model=instance._meta.label,
        object_id=str(instance.pk),
        object_repr=str(instance)[:255],
        old_value=old,
        new_value=new,
        reason=reason[:255],
        ip_address=ip or None,
    )


def register(model, fields=None):
    uid = f"audit-{model._meta.label}"

    def _pre(sender, instance, **kwargs):
        if instance._state.adding:
            instance._audit_old = None
            return
        previous = sender.objects.filter(pk=instance.pk).first()
        instance._audit_old = _snapshot(previous, fields) if previous else None

    def _post(sender, instance, created, **kwargs):
        new = _snapshot(instance, fields)
        if created:
            log("create", instance, None, new)
            return
        old = getattr(instance, "_audit_old", None) or {}
        changed = [k for k in new if old.get(k) != new.get(k)]
        if not changed:
            return
        log("update", instance, {k: old.get(k) for k in changed}, {k: new[k] for k in changed})

    def _delete(sender, instance, **kwargs):
        log("delete", instance, _snapshot(instance, fields), None)

    pre_save.connect(_pre, sender=model, weak=False, dispatch_uid=uid + "-pre")
    post_save.connect(_post, sender=model, weak=False, dispatch_uid=uid + "-post")
    post_delete.connect(_delete, sender=model, weak=False, dispatch_uid=uid + "-del")
