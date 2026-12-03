import csv
import io
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from apps.accounts.models import User
from apps.institutions.models import Institution, Membership
def _admin(user):
    return getattr(user, "role", "") in ("school_admin", "platform_admin") or user.is_staff
@login_required(login_url="/accounts/login/")
def bulk_import_page(request):
    if not _admin(request.user):
        return JsonResponse({"detail": "forbidden"}, status=403)
    return render(request, "accounts/bulk_import.html")
@csrf_exempt
@login_required(login_url="/accounts/login/")
def bulk_import_upload(request):
    if not _admin(request.user):
        return JsonResponse({"detail": "forbidden"}, status=403)
    f = request.FILES.get("file")
    if not f:
        return JsonResponse({"detail": "no file"}, status=400)
    try:
        reader = csv.DictReader(io.StringIO(f.read().decode("utf-8-sig")))
        rows = list(reader)
    except Exception as e:
        return JsonResponse({"detail": "could not parse CSV: %s" % e}, status=400)
    if not rows:
        return JsonResponse({"detail": "CSV is empty"}, status=400)
    if not {"username", "email", "password", "role"}.issubset(set(reader.fieldnames or [])):
        return JsonResponse({"detail": "CSV needs columns: username,email,password,role"}, status=400)
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    inst = mem.institution if mem else Institution.objects.first()
    created, skipped, errors = [], [], []
    for i, row in enumerate(rows):
        un = (row.get("username") or "").strip()
        em = (row.get("email") or "").strip()
        pw = row.get("password") or ""
        rl = (row.get("role") or "learner").strip()
        if not un or not em:
            skipped.append({"row": i + 2, "reason": "missing username or email"}); continue
        if User.objects.filter(username=un).exists():
            skipped.append({"row": i + 2, "reason": "username exists"}); continue
        try:
            u = User.objects.create_user(username=un, email=em, password=pw, role=rl)
            u.first_name = (row.get("first_name") or "").strip()
            u.last_name = (row.get("last_name") or "").strip()
            u.save()
            if inst:
                Membership.objects.get_or_create(user=u, institution=inst, defaults={"role": rl, "is_active": True})
            created.append({"username": un, "role": rl})
        except Exception as e:
            errors.append({"row": i + 2, "username": un, "error": str(e)})
    return JsonResponse({"created": created, "skipped": skipped, "errors": errors,
                         "total": len(rows), "success": len(created),
                         "failed": len(skipped) + len(errors)})
