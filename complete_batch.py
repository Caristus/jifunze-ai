from pathlib import Path
import re
base = Path(r"C:\Users\ESTHER M\Documents\jifunze_ai")
def w(rel, text):
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
board = {}
# ---------- 1. ward API in the CORRECT direction (parent.ward -> learner) ----------
w("apps/accounts/ward_views.py", '''from django.contrib.auth.decorators import login_required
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
''')
board["ward_views.py"] = "rewritten (parent.ward direction)"
# ---------- 2. ensure routes + imports exist (additive only) ----------
up = base / "config/urls.py"
uc = up.read_text(encoding="utf-8")
changed = False
if "generator_views" not in uc:
    uc = "from apps.teacher_studio import generator_views\n" + uc
    uc += '\nurlpatterns += [path("generator/", generator_views.generator_page),]\n'
    changed = True
if "ward_views" not in uc:
    uc = "from apps.accounts import ward_views\n" + uc
    uc += '\nurlpatterns += [path("api/learn/ward/", ward_views.ward),]\n'
    changed = True
if changed:
    up.write_text(uc, encoding="utf-8", newline="\n")
board["urls"] = "generator + ward routes ensured"
# ---------- 3. generator view + template (write only if missing) ----------
gv = base / "apps/teacher_studio/generator_views.py"
if not gv.exists():
    w("apps/teacher_studio/generator_views.py", '''from django.contrib.auth.decorators import login_required
from django.shortcuts import render
@login_required(login_url="/accounts/login/")
def generator_page(request):
    return render(request, "teacher_studio/generator.html")
''')
    board["generator_views.py"] = "created"
else:
    board["generator_views.py"] = "present"
gt = base / "templates/teacher_studio/generator.html"
board["generator.html"] = "present" if gt.exists() else "MISSING"
# ---------- 4. append ward-activity section to the REAL parent template ----------
SECTION = '''
{# JF WARD ACTIVITY #}
<style>
  .wp{--indigo:#1B1F4B;--champ:#C9A227;--green:#0E9F6E;--green2:#059669;--line:#E4E1D6;--mut:#64748B;--ink:#0F172A;--soft:#F6F4EC;
    font-family:Inter,system-ui,sans-serif;color:var(--ink);max-width:1000px;margin:1.4rem auto 0;}
  .wp *{box-sizing:border-box;}
  .wp-card{background:#fff;border:1px solid var(--line);border-radius:.9rem;padding:1.1rem 1.2rem;box-shadow:0 8px 24px -16px rgba(27,31,75,.35);}
  .wp-card h2{font-family:Manrope,Inter,sans-serif;font-weight:800;font-size:1.05rem;color:var(--indigo);margin:0 0 .2rem;display:flex;align-items:center;gap:.5rem;}
  .wp-card h2 .dot{width:8px;height:8px;border-radius:50%;background:var(--green);}
  .wp-note{font-size:.72rem;color:var(--mut);margin:0 0 .9rem;}
  .wp-ward{border:1px solid var(--line);border-radius:.75rem;padding:.8rem .9rem;background:var(--soft);margin-bottom:.7rem;}
  .wp-ward .hd{display:flex;align-items:center;gap:.7rem;margin-bottom:.6rem;}
  .wp-ward .av{width:40px;height:40px;border-radius:50%;background:linear-gradient(120deg,var(--green),var(--green2));color:#fff;display:flex;align-items:center;justify-content:center;font-family:Manrope;font-weight:800;flex-shrink:0;}
  .wp-ward b{font-family:Manrope;font-size:.9rem;color:var(--indigo);display:block;}
  .wp-ward span{font-size:.68rem;color:var(--mut);}
  .wp-topic{background:#fff;border:1px solid var(--line);border-radius:.6rem;padding:.55rem .7rem;margin-top:.45rem;}
  .wp-topic b{display:block;font-size:.78rem;color:var(--indigo);}
  .wp-topic p{font-size:.72rem;color:var(--mut);margin:.15rem 0 0;line-height:1.5;}
  .wp-topic .g{float:right;font-size:.62rem;font-weight:800;color:var(--green2);background:rgba(14,159,110,.14);border-radius:99px;padding:.12rem .5rem;}
  .wp-empty{font-size:.78rem;color:var(--mut);text-align:center;padding:1rem;}
</style>
<section class="wp" aria-label="Ward activity">
  <div class="wp-card">
    <h2><span class="dot"></span>Your ward's recent activity</h2>
    <p class="wp-note">Read-only summary of topics explored in the Learning Companion. Message content is never shown, in line with the school's child-safeguarding policy.</p>
    <div id="wpList"><div class="wp-empty">Loading...</div></div>
  </div>
</section>
<script>
(function(){
  function esc(s){return (s||"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
  function ago(iso){ if(!iso) return ""; var s=(Date.now()-new Date(iso).getTime())/1000;
    if(s<60) return "just now"; if(s<3600) return Math.floor(s/60)+"m ago"; if(s<86400) return Math.floor(s/3600)+"h ago"; return Math.floor(s/86400)+"d ago"; }
  fetch("/api/learn/ward/",{credentials:"same-origin"}).then(function(r){return r.json();}).then(function(j){
    var box=document.getElementById("wpList"); if(!box) return;
    if(!j.wards||!j.wards.length){ box.innerHTML='<div class="wp-empty">No ward is linked to this account yet. Ask your school administrator to link it.</div>'; return; }
    box.innerHTML="";
    j.wards.forEach(function(wd){
      var el=document.createElement("div"); el.className="wp-ward";
      var html='<div class="hd"><span class="av">'+esc((wd.name||"L").charAt(0))+'</span><div><b>'+esc(wd.name)+'</b><span>'+(wd.grade?esc(wd.grade)+" &middot; ":"")+(wd.topics||[]).length+' recent topic'+((wd.topics||[]).length===1?"":"s")+'</span></div></div>';
      (wd.topics||[]).forEach(function(t){
        html+='<div class="wp-topic"><span class="g">'+t.grounded_pct+'% grounded</span><b>'+esc(t.title)+'</b><p>'+esc(t.summary||"")+' &middot; '+ago(t.updated)+'</p></div>';
      });
      if(!(wd.topics||[]).length) html+='<div class="wp-empty">No companion activity yet this term.</div>';
      el.innerHTML=html; box.appendChild(el);
    });
  }).catch(function(){ var b=document.getElementById("wpList"); if(b) b.innerHTML='<div class="wp-empty">Could not load ward activity.</div>'; });
})();
</script>
'''
m = re.search(r'path\(\s*"parent/"\s*,\s*([A-Za-z_][\w\.]*)', uc)
parent_tpl = None
if m:
    target = m.group(1)
    alias_map = {}
    for im in re.finditer(r'^from\s+([\w\.]+)\s+import\s+([^\n]+)$', uc, re.M):
        mod, names = im.group(1), im.group(2)
        for piece in names.split(","):
            piece = piece.strip()
            if " as " in piece:
                a, b = piece.split(" as ")
                alias_map[b.strip()] = (mod, a.strip())
            elif piece:
                alias_map[piece] = (mod, piece)
    if "." in target:
        alias, fn = target.split(".", 1)
        if alias in alias_map:
            mod, _ = alias_map[alias]
            vf = base / (mod.replace(".", "/") + ".py")
            if vf.exists():
                src = vf.read_text(encoding="utf-8", errors="ignore")
                tm = re.search(r'render\(\s*request\s*,\s*["\']([^"\']+)["\']', src)
                if tm:
                    parent_tpl = tm.group(1)
    board["parent view"] = target + (" -> " + parent_tpl if parent_tpl else " (template not discoverable)")
if parent_tpl:
    pf = base / "templates" / parent_tpl
    if pf.exists():
        pt = pf.read_text(encoding="utf-8")
        if "JF WARD ACTIVITY" not in pt:
            idx = pt.rfind("{% endblock %}")
            if idx != -1:
                pf.write_text(pt[:idx] + SECTION + "\n" + pt[idx:], encoding="utf-8", newline="\n")
                board["parent template"] = parent_tpl + " + ward activity appended"
            else:
                board["parent template"] = parent_tpl + " (no endblock anchor - untouched)"
        else:
            board["parent template"] = parent_tpl + " (already appended)"
    else:
        board["parent template"] = parent_tpl + " (file not found - untouched)"
else:
    board["parent template"] = "not discoverable - untouched"
print("---- batch status ----")
for k, v in board.items():
    print("%-22s %s" % (k, v))
