import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.urls import resolve
for p in ("/approvals/", "/sovereignty/", "/analytics/"):
    try:
        m = resolve(p)
        print(p, "->", m.func.__module__ + "." + getattr(m.func, "__name__", "?"))
    except Exception as e:
        print(p, "resolve error:", e)
from pathlib import Path
src = Path(r"C:\Users\ESTHER M\Documents\jifunze_ai\apps\accounts\extra_views.py").read_text(encoding="utf-8", errors="ignore")
for fn in ("approvals_page", "sovereignty_page", "analytics_page"):
    i = src.find("def " + fn)
    print("---", fn, "guard snippet:", (src[i:i+260].replace("\n", " | ") if i >= 0 else "NOT FOUND"))
