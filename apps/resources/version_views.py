import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from apps.resources.models import LearningResource, ResourceVersion
TEXT_FIELDS = ("extracted_text", "text_content", "text", "body", "content")
def _snapshot(r):
    out = {}
    for f in TEXT_FIELDS:
        v = getattr(r, f, None)
        if isinstance(v, str):
            out[f] = v
    return out
@login_required(login_url="/accounts/login/")
def resource_history(request, rid):
    r = LearningResource.objects.filter(id=rid).first()
    if not r:
        return JsonResponse({"detail": "not found"}, status=404)
    vs = ResourceVersion.objects.filter(resource=r)
    return JsonResponse({"id": str(r.id), "title": r.title,
                         "current": (vs.first().version if vs.exists() else 0),
                         "history": [{"version": v.version, "note": v.note,
                                      "created": v.created_at.isoformat()} for v in vs]})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def resource_save_version(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    r = LearningResource.objects.filter(id=body.get("id")).first()
    if not r:
        return JsonResponse({"detail": "not found"}, status=404)
    last = ResourceVersion.objects.filter(resource=r).first()
    v = ResourceVersion.objects.create(resource=r, version=(last.version + 1 if last else 1),
                                       snapshot=_snapshot(r), note=(body.get("note") or "")[:200],
                                       created_by=request.user)
    return JsonResponse({"saved": True, "version": v.version})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def resource_restore(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    r = LearningResource.objects.filter(id=body.get("id")).first()
    v = ResourceVersion.objects.filter(resource=r, version=body.get("version")).first() if r else None
    if not v:
        return JsonResponse({"detail": "version not found"}, status=404)
    last = ResourceVersion.objects.filter(resource=r).first()
    ResourceVersion.objects.create(resource=r, version=(last.version + 1 if last else 1),
                                   snapshot=_snapshot(r), note="pre-restore backup",
                                   created_by=request.user)
    for f, val in (v.snapshot or {}).items():
        if hasattr(r, f):
            setattr(r, f, val)
    r.save()
    return JsonResponse({"restored": True, "from_version": v.version})

@login_required(login_url="/accounts/login/")
def resource_list(request):
    from apps.institutions.models import Membership
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    qs = LearningResource.objects.all()
    if mem and any(f.name == "institution" for f in LearningResource._meta.get_fields()):
        qs = qs.filter(institution_id=mem.institution_id)
    out = []
    for r in qs.order_by("title")[:200]:
        out.append({"id": str(r.id), "title": r.title})
    return JsonResponse({"resources": out})

# JF-APPROVAL-NOTIFY
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
@receiver(pre_save, sender=LearningResource)
def _stash_old_status(sender, instance, **kwargs):
    instance._old_status = None
    if instance.pk and any(f.name == "status" for f in sender._meta.get_fields()):
        instance._old_status = sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
@receiver(post_save, sender=LearningResource)
def _notify_decision(sender, instance, created, **kwargs):
    try:
        new = getattr(instance, "status", None)
        old = getattr(instance, "_old_status", None)
        if new and new != old and new in ("approved", "rejected"):
            user = getattr(instance, "uploaded_by", None)
            if user is not None:
                from apps.accounts.notification_views import create_notification
                create_notification(
                    user,
                    "Resource %s" % new,
                    '"%s" was %s by your school administrator.' % (instance.title, new),
                    "/library/",
                )
    except Exception:
        pass
