import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from apps.institutions.models import Membership
from apps.teacher_studio.models import TeachingArtifact
def _inst(user):
    mem = Membership.objects.filter(user=user, is_active=True).first()
    return mem.institution if mem else None
def _obj(inst, user, aid):
    if not aid or not inst:
        return None
    return TeachingArtifact.objects.filter(id=aid, institution=inst, created_by=user).first()
def _row(a):
    return {
        "id": str(a.id),
        "topic": a.topic or "Untitled",
        "type": getattr(a, "artifact_type", "") or "",
        "updated": a.updated_at.isoformat() if getattr(a, "updated_at", None) else None,
        "created": a.created_at.isoformat() if getattr(a, "created_at", None) else None,
    }
@login_required(login_url="/accounts/login/")
def list_artifacts(request):
    inst = _inst(request.user)
    qs = TeachingArtifact.objects.filter(institution=inst, created_by=request.user) if inst else TeachingArtifact.objects.none()
    return JsonResponse({"artifacts": [_row(a) for a in qs.order_by("-updated_at", "-id")]})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def save_to_library(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    inst = _inst(request.user)
    a = _obj(inst, request.user, body.get("id"))
    if not a:
        return JsonResponse({"detail": "not found"}, status=404)
    try:
        from apps.resources.models import LearningResource
    except Exception:
        return JsonResponse({"detail": "library unavailable"}, status=500)
    def has(name):
        return any(f.name == name for f in LearningResource._meta.get_fields())
    data = {
        "institution": inst,
        "title": (a.topic or "Untitled").strip()[:200],
        "uploaded_by": request.user,
    }
    if has("artifact_type") and getattr(a, "artifact_type", None):
        data["artifact_type"] = a.artifact_type
    content = ""
    for fn in ("content", "body", "text_content", "extracted_text"):
        v = getattr(a, fn, None)
        if isinstance(v, str) and v.strip():
            content = v
            break
        if isinstance(v, dict):
            content = json.dumps(v)
            break
    if has("text_content") and content:
        data["text_content"] = content
    elif has("body") and content:
        data["body"] = content
    elif has("extracted_text") and content:
        data["extracted_text"] = content
    if has("status"):
        data["status"] = "pending"
    elif has("approved"):
        data["approved"] = False
    r = LearningResource.objects.create(**data)
    return JsonResponse({"saved": True, "id": str(r.id), "title": r.title})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def delete_artifact(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    inst = _inst(request.user)
    a = _obj(inst, request.user, body.get("id"))
    if a:
        a.delete()
    return JsonResponse({"deleted": bool(a)})

@login_required(login_url="/accounts/login/")
def artifact_detail(request, aid):
    inst = _inst(request.user)
    a = _obj(inst, request.user, aid)
    if not a:
        return JsonResponse({"detail": "not found"}, status=404)
    content = None
    for fn in ("content", "body", "text_content"):
        val = getattr(a, fn, None)
        if val not in (None, ""):
            content = val
            break
    return JsonResponse({
        "id": str(a.id),
        "topic": a.topic or "Untitled",
        "type": getattr(a, "artifact_type", "") or "",
        "content": content,
        "updated": a.updated_at.isoformat() if getattr(a, "updated_at", None) else None,
    })

# JF-ASSIGN-NOTIFY
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.teacher_studio.models import TeachingArtifact
@receiver(post_save, sender=TeachingArtifact)
def _notify_assignment(sender, instance, created, **kwargs):
    if not created:
        return
    kind = getattr(instance, "artifact_type", "") or ""
    if kind != "assignment":
        return
    try:
        from apps.accounts.models import User
        from apps.accounts.notification_views import create_notification
        from apps.institutions.models import Membership
        uids = list(Membership.objects.filter(institution=instance.institution, role="learner",
                                              is_active=True).values_list("user_id", flat=True)[:100])
        for u in User.objects.filter(id__in=uids):
            create_notification(
                u,
                "New assignment: %s" % instance.topic,
                "Your teacher posted a new assignment. Open the Learning Companion to review the task.",
                "/learn/",
            )
    except Exception:
        pass
