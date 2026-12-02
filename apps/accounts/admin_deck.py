from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
@staff_member_required
def stats(request):
    counts = {}
    recent = []
    try:
        from apps.accounts.models import User
        counts["users"] = User.objects.count()
    except Exception:
        counts["users"] = 0
    for key, path in (("institutions", "apps.institutions.models.Institution"),
                      ("resources", "apps.resources.models.LearningResource"),
                      ("artifacts", "apps.teacher_studio.models.TeachingArtifact"),
                      ("marking", "apps.teacher_studio.models.MarkingJob"),
                      ("conversations", "apps.learning.models.Conversation")):
        try:
            mod, cls = path.rsplit(".", 1)
            import importlib
            counts[key] = getattr(importlib.import_module(mod), cls).objects.count()
        except Exception:
            counts[key] = 0
    try:
        from apps.audit.models import AuditEvent
        counts["audit"] = AuditEvent.objects.count()
        for e in AuditEvent.objects.order_by("-id")[:6]:
            recent.append({"action": e.action,
                           "actor": getattr(getattr(e, "actor", None), "username", "") or "system",
                           "when": e.created_at.isoformat()})
    except Exception:
        counts["audit"] = 0
    return JsonResponse({"counts": counts, "recent": recent})
