from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from apps.analytics.models import AnalyticsEvent
from apps.institutions.models import Membership
@login_required(login_url="/accounts/login/")
def dashboard(request):
    return render(request, "analytics/dashboard.html")
@login_required(login_url="/accounts/login/")
def api_overview(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    if not mem:
        return JsonResponse({"detail": "no institution"}, status=400)
    inst = mem.institution
    learners = list(Membership.objects.filter(institution=inst, role="learner", is_active=True)
                    .values_list("user_id", flat=True))
    stats = {"learners": len(learners), "conversations": 0, "grounded": 0, "web": 0,
             "total_events": AnalyticsEvent.objects.filter(institution=inst).count(),
             "top_learners": [], "recent_events": []}
    try:
        from apps.learning.models import GroundedMessage, GroundedThread
        threads = GroundedThread.objects.filter(user_id__in=learners)
        msgs = GroundedMessage.objects.filter(thread__in=threads, role="assistant")
        stats["conversations"] = threads.count()
        stats["grounded"] = msgs.filter(matched=True).count()
        web = 0
        for srcs in msgs.values_list("sources", flat=True):
            if any((s or {}).get("kind") == "web" for s in (srcs or [])):
                web += 1
        stats["web"] = web
        from apps.accounts.models import User
        top = []
        for uid in learners[:40]:
            t = threads.filter(user_id=uid)
            if not t.exists():
                continue
            m = msgs.filter(thread__in=t)
            total = m.count()
            if not total:
                continue
            u = User.objects.filter(id=uid).first()
            top.append({
                "name": (u.get_full_name() or u.username) if u else "Learner %s" % uid,
                "threads": t.count(),
                "grounded_pct": round(m.filter(matched=True).count() / total * 100, 1),
            })
        top.sort(key=lambda x: (-x["threads"], -x["grounded_pct"]))
        stats["top_learners"] = top[:10]
    except Exception:
        pass
    stats["recent_events"] = [
        {"id": e.id, "type": e.event_type, "created": e.created_at.isoformat()}
        for e in AnalyticsEvent.objects.filter(institution=inst).order_by("-created_at")[:12]
    ]
    return JsonResponse(stats)
