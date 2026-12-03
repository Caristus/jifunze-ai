from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
@login_required(login_url="/accounts/login/")
def ward(request):
    user = request.user
    ward_user = getattr(user, "ward", None)
    wards = []
    if ward_user is not None:
        topics = []
        try:
            from apps.learning.models import GroundedMessage, GroundedThread
            threads = GroundedThread.objects.filter(user=ward_user).order_by("-updated_at")[:8]
            for t in threads:
                msgs = t.messages.filter(role="assistant")
                total = msgs.count()
                matched = msgs.filter(matched=True).count()
                first_q = t.messages.filter(role="user").first()
                topics.append({
                    "title": t.title,
                    "summary": (first_q.content_md[:140] if first_q else ""),
                    "conversations": 1,
                    "grounded_pct": round(matched / total * 100) if total else 0,
                    "updated": t.updated_at.isoformat(),
                })
        except Exception:
            topics = []
        wards.append({
            "id": str(ward_user.id),
            "name": ward_user.get_full_name() or ward_user.username,
            "grade": str(getattr(ward_user, "grade", "") or getattr(ward_user, "grade_level", "") or ""),
            "topics": topics,
        })
    return JsonResponse({"wards": wards})
