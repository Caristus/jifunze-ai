import json
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from apps.accounts.models import Notification
def create_notification(user, title, message, link=""):
    n = Notification.objects.create(user=user, title=title, message=message, link=link)
    try:
        if user.email:
            send_mail("[JIFUNZE AI] " + title, message, "no-reply@jifunze.ai", [user.email], fail_silently=True)
    except Exception:
        pass
    return n
@login_required(login_url="/accounts/login/")
def notification_list(request):
    ns = Notification.objects.filter(user=request.user)[:20]
    return JsonResponse({
        "unread": Notification.objects.filter(user=request.user, is_read=False).count(),
        "notifications": [{"id": n.id, "title": n.title, "message": n.message, "link": n.link,
                           "is_read": n.is_read, "created": n.created_at.isoformat()} for n in ns]})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def notification_mark_read(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    if body.get("id"):
        Notification.objects.filter(id=body["id"], user=request.user).update(is_read=True)
    else:
        Notification.objects.filter(user=request.user).update(is_read=True)
    return JsonResponse({"ok": True})
