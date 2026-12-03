import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.test import Client
from apps.accounts.models import User
CORE = ["/", "/learn/", "/library/", "/studio/", "/marking/", "/generator/",
        "/parent/", "/upload/",
        "/api/notifications/", "/api/resources/list/", "/api/learn/grounded/options/",
        "/api/learn/grounded/threads/", "/marking/api/jobs/", "/api/analytics/overview/"]
GOV = ["/approvals/", "/sovereignty/", "/analytics/", "/onboard/", "/ai-config/",
       "/analytics/dashboard/"]
ROLES = [("learner.demo", "learner"), ("teacher.demo", "teacher"),
         ("parent.demo", "parent"), ("Caristus_Mugendi", "admin")]
fails = []
print("=" * 70)
for username, label in ROLES:
    u = User.objects.filter(username=username).first()
    if not u:
        print("%-18s MISSING USER" % label)
        fails.append(label + ": missing user")
        continue
    c = Client(raise_request_exception=False)
    c.force_login(u)
    bad = []
    for path in CORE:
        try:
            r = c.get(path)
            if r.status_code in (404, 500):
                bad.append("%s=%s" % (path, r.status_code))
        except Exception as e:
            bad.append("%s=EXC(%s)" % (path, type(e).__name__))
    for path in GOV:
        try:
            r = c.get(path)
            want = 200 if label == "admin" else 403
            if r.status_code != want:
                bad.append("%s=%s(want %s)" % (path, r.status_code, want))
        except Exception as e:
            bad.append("%s=EXC(%s)" % (path, type(e).__name__))
    for path, want in (("/bulk-import/", 200 if label == "admin" else 403),
                       ("/admin/", 200 if u.is_staff else 302)):
        try:
            r = c.get(path)
            if r.status_code != want:
                bad.append("%s=%s(want %s)" % (path, r.status_code, want))
        except Exception as e:
            bad.append("%s=EXC(%s)" % (path, type(e).__name__))
    status = "PASS" if not bad else "FAIL"
    print("%-18s %s   %s" % (label, status, "; ".join(bad) if bad else "all routes healthy"))
    if bad:
        fails.append(label + ": " + "; ".join(bad))
print("=" * 70)
if fails:
    print("SMOKE FAILURES: %d" % len(fails))
    for f in fails:
        print(" -", f)
    raise SystemExit(1)
print("SMOKE VERIFIED: 4 roles x %d routes, no dead links, role boundaries intact" % (len(CORE) + len(GOV) + 2))
