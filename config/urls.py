from apps.accounts import bulk_import_views
from apps.teacher_studio import ai_quiz_views
from apps.resources import version_views
from apps.accounts import notification_views
from apps.analytics import views as jf_analytics_views
from apps.accounts import ward_views
from apps.teacher_studio import generator_views
from apps.teacher_studio import artifacts_views
from apps.learning import grounded
from apps.accounts import admin_deck
from apps.teacher_studio import marking_views
from apps.dashboard import analytics_views, api_docs_views
from apps.accounts import extra_views
from apps.accounts import bulk_views
from apps.governance import centre_views
from apps.learning import ask_views
from apps.learning import progress_views
from apps.resources import semantic_views
from apps.resources import library_views
from django.contrib import admin
from django.urls import path, include
from apps.institutions import views as institutions_views
from django.conf import settings
from django.conf.urls.static import static
from apps.accounts import views as accounts_views
from apps.learning import views as learning_views
from apps.teacher_studio import views as studio_views
from apps.governance import views as governance_views
from apps.resources import views as resources_views
from apps.ai_gateway import views as ai_gateway_views
from apps.ai_gateway import views as ai_gateway_views
urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("theme/set/<str:name>/", accounts_views.set_theme, name="set_theme"),
    path("api/learning/", include("apps.learning.urls")),
    path("api/teacher/", include("apps.teacher_studio.urls")),
    path("api/governance/", include("apps.governance.urls")),
    path("", accounts_views.home, name="home"),
    path("learn/", learning_views.companion_page, name="companion"),
    path("studio/", studio_views.studio_page, name="studio"),
    path("governance/", governance_views.centre_page, name="governance"),
    path("health/", governance_views.system_health, name="health"),
    path("health/", governance_views.system_health, name="health"),
    path("ai-config/", ai_gateway_views.ai_config, name="ai_config"),
    path("onboard/", institutions_views.bulk_onboard, name="bulk_onboard"),
    path("ai-config/", ai_gateway_views.ai_config, name="ai_config"),
    path("onboard/", institutions_views.bulk_onboard, name="bulk_onboard"),
    path("upload/", resources_views.upload_resource, name="upload"),
    path("library/", library_views.library_page, name="library"),
    path("api/learn/progress/", progress_views.progress),
    path("api/resources/semantic_search/", semantic_views.search),
    path("api/learn/ask/", ask_views.ask),
    path("api/learn/has_sources/", ask_views.has_sources),
    path("api/learn/history/", ask_views.history),
    path("onboard/", bulk_views.onboard_page),
    path("onboard/run/", bulk_views.onboard_run),
    path("onboard/csv/", bulk_views.onboard_csv),
    path("sovereignty/", centre_views.centre_page),
    path("sovereignty/action/", centre_views.centre_action),
    path("sovereignty/export/", centre_views.centre_export),
    path("home/", extra_views.role_home),
    path("approvals/", extra_views.approvals_page),
    path("approvals/action/", extra_views.approval_action),
    path("approvals/require/", extra_views.require_approval_toggle),
    path("community/", extra_views.community_page),
    path("share/toggle/", extra_views.share_toggle),
    path("bookmark/toggle/", extra_views.bookmark_toggle),
    path("parent/", extra_views.parent_page),
    path("accounts/2fa/", extra_views.twofa_page),
    path("accounts/verify/send/", extra_views.verify_send),
    path("accounts/verify/<str:token>/", extra_views.verify_confirm),
    path("analytics/", analytics_views.analytics_page),
    path("api/docs/", api_docs_views.api_docs_page),
    path("offline/", lambda request: __import__("django.shortcuts").shortcuts.render(request, "offline.html"), name="offline"),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)













urlpatterns += [
    path("marking/", marking_views.marking_page),
    path("marking/api/jobs/", marking_views.api_jobs),
    path("marking/api/job/", marking_views.api_job),
    path("marking/api/extract/", marking_views.api_extract),
    path("marking/api/resource/<str:rid>/text/", marking_views.resource_text),
    path("marking/api/save/", marking_views.api_save),
    path("marking/api/delete/", marking_views.api_delete),
]

urlpatterns += [path("admin-deck/stats/", admin_deck.stats)]

urlpatterns += [
    path("api/learn/grounded/ask/", grounded.ask),
    path("api/learn/grounded/options/", grounded.options),
    path("api/learn/grounded/feedback/", grounded.feedback),
    path("api/learn/grounded/rename/", grounded.thread_rename),
    path("api/learn/grounded/threads/", grounded.threads),
    path("api/learn/grounded/thread/<int:tid>/", grounded.thread_detail),
    path("api/learn/grounded/delete/", grounded.thread_delete),
]

urlpatterns += [
    path("api/teacher/my-artifacts/", artifacts_views.list_artifacts),
    path("api/teacher/save-to-library/", artifacts_views.save_to_library),
    path("api/teacher/delete-artifact/", artifacts_views.delete_artifact),
    path("api/teacher/artifact/<str:aid>/", artifacts_views.artifact_detail),
]

urlpatterns += [path("generator/", generator_views.generator_page),]

urlpatterns += [path("api/learn/ward/", ward_views.ward),
    path("parent/", lambda r: __import__("django.shortcuts", fromlist=["render"]).render(r, "accounts/parent.html"))]


urlpatterns += [
    path("analytics/dashboard/", jf_analytics_views.dashboard, name="analytics_dashboard"),
    path("api/analytics/overview/", jf_analytics_views.api_overview, name="api_analytics_overview"),
]

urlpatterns += [
    path("api/notifications/", notification_views.notification_list),
    path("api/notifications/read/", notification_views.notification_mark_read),
    path("api/resources/list/", version_views.resource_list),
    path("api/resources/<str:rid>/history/", version_views.resource_history),
    path("api/resources/version/save/", version_views.resource_save_version),
    path("api/resources/version/restore/", version_views.resource_restore),
    path("api/teacher/ai-quiz/", ai_quiz_views.ai_generate_quiz),
]

urlpatterns += [
    path("bulk-import/", bulk_import_views.bulk_import_page),
    path("api/accounts/bulk-import/", bulk_import_views.bulk_import_upload),
]
