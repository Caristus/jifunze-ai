from pathlib import Path
import subprocess
base = Path(r"C:\Users\ESTHER M\Documents\jifunze_ai")
def git(*args):
    return subprocess.run(["git"] + list(args), cwd=base, capture_output=True, text=True)
PLAN = [
    {"path": "apps/accounts/bulk_views.py", "new": "apps/accounts/bulk_import_views.py",
     "alias": "bulk_import_views", "imp": "from apps.accounts import bulk_import_views",
     "routes": [("bulk_views.bulk_import_page", "bulk_import_views.bulk_import_page"),
                ("bulk_views.bulk_import_upload", "bulk_import_views.bulk_import_upload")]},
    {"path": "apps/accounts/notification_views.py", "new": "apps/accounts/notif_views.py",
     "alias": "notif_views", "imp": "from apps.accounts import notif_views",
     "routes": [("notification_views.notification_list", "notif_views.notification_list"),
                ("notification_views.notification_mark_read", "notif_views.notification_mark_read")]},
    {"path": "apps/resources/version_views.py", "new": "apps/resources/resource_version_views.py",
     "alias": "resource_version_views", "imp": "from apps.resources import resource_version_views",
     "routes": [("version_views.resource_history", "resource_version_views.resource_history"),
                ("version_views.resource_save_version", "resource_version_views.resource_save_version"),
                ("version_views.resource_restore", "resource_version_views.resource_restore")]},
    {"path": "apps/teacher_studio/ai_quiz_views.py", "new": "apps/teacher_studio/ai_quiz_gen_views.py",
     "alias": "ai_quiz_gen_views", "imp": "from apps.teacher_studio import ai_quiz_gen_views",
     "routes": [("ai_quiz_views.ai_generate_quiz", "ai_quiz_gen_views.ai_generate_quiz")]},
]
up = base / "config/urls.py"
uc = up.read_text(encoding="utf-8-sig")
report = []
for item in PLAN:
    p = base / item["path"]
    mine = p.read_text(encoding="utf-8-sig") if p.exists() else ""
    at_head = git("cat-file", "-e", "HEAD:" + item["path"]).returncode == 0
    if at_head:
        git("checkout", "HEAD", "--", item["path"])
        (base / item["new"]).write_text(mine, encoding="utf-8", newline="\n")
        for old, new in item["routes"]:
            uc = uc.replace(old, new)
        if item["alias"] not in uc:
            uc = item["imp"] + "\n" + uc
        report.append("restored original %s ; my code -> %s" % (item["path"], item["new"]))
    else:
        report.append("%s did not exist before ; kept as-is" % item["path"])
up.write_text(uc, encoding="utf-8", newline="\n")
print("\n".join(report))
