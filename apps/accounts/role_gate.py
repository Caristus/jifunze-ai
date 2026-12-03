from django.http import HttpResponseForbidden
ADMIN_ONLY = ("/approvals/", "/sovereignty/", "/analytics/", "/onboard/", "/ai-config/")
PRIVILEGED = ("school_admin", "platform_admin")
BANNER = (
    "<div style=\"max-width:1100px;margin:1rem auto 0;padding:.6rem 1rem;background:#1B1F4B;color:#fff;"
    "border-left:4px solid #C9A227;border-radius:.5rem;font:600 .8rem Inter,system-ui,sans-serif;\">"
    "Viewing Data Sovereignty Centre for: <b style=\"color:#C9A227\">%s</b> &mdash; scoped to this institution only.</div>"
)
class RoleGateMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        user = getattr(request, "user", None)
        path = request.path or ""
        if user is not None and getattr(user, "is_authenticated", False):
            role = getattr(user, "role", "") or ""
            if path.startswith(ADMIN_ONLY) and role not in PRIVILEGED and not getattr(user, "is_staff", False):
                return HttpResponseForbidden(
                    "This area is restricted to school and platform administrators. "
                    "Your role (%s) does not include governance access." % (role or "unknown")
                )
        response = self.get_response(request)
        try:
            if (path == "/sovereignty/" and user is not None and getattr(user, "is_authenticated", False)
                    and response.status_code == 200
                    and (response.get("Content-Type") or "").startswith("text/html")):
                from apps.institutions.models import Membership
                mem = Membership.objects.filter(user=user, is_active=True).select_related("institution").first()
                if mem and mem.institution:
                    name = mem.institution.name
                    raw = response.content.decode("utf-8", "ignore")
                    if name and name not in raw:
                        html = BANNER % name
                        if "</body>" in raw:
                            raw = raw.replace("</body>", html + "</body>", 1)
                        else:
                            raw = raw + html
                        response.content = raw.encode("utf-8")
        except Exception:
            pass
        return response
