import re
import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from apps.institutions.models import Membership
from apps.teacher_studio.models import MarkingJob
def _is_junk(name):
    b = (name or "").replace("\\", "/").split("/")[-1].lower()
    return (b.startswith("._") or b.startswith(".~") or b.endswith(".tmp")
            or b in (".ds_store", "thumbs.db") or "__macosx" in (name or "").lower())
def _silence_mupdf():
    try:
        import fitz
        fitz.TOOLS.mupdf_display_errors(False)
        fitz.TOOLS.mupdf_display_warnings(False)
    except Exception:
        pass
def _extract(upload):
    name = (upload.name or "").lower()
    if _is_junk(name):
        return ""
    raw = upload.read()
    if name.endswith(".pdf"):
        try:
            import fitz
            _silence_mupdf()
            doc = fitz.open(stream=raw, filetype="pdf")
            return "\n".join(p.get_text() for p in doc)
        except Exception:
            pass
    if name.endswith(".docx"):
        try:
            import io
            import docx
            d = docx.Document(io.BytesIO(raw))
            return "\n".join(p.text for p in d.paragraphs)
        except Exception:
            pass
    try:
        return raw.decode("utf-8-sig", errors="ignore")
    except Exception:
        return ""
PAPER = """1. Define photosynthesis and state its overall equation.
2. Name the organelle and pigment involved in photosynthesis.
3. State two products of the light-dependent reactions.
4. Explain the role of the Calvin cycle.
5. List two factors affecting the rate of photosynthesis."""
SCHEME = """1. (2 marks) process by which green plants make food using light energy; 6CO2 + 6H2O + light -> C6H12O6 + 6O2
2. (2 marks) chloroplast; chlorophyll
3. (2 marks) ATP; NADPH
4. (2 marks) fixes carbon dioxide into glucose; uses ATP and NADPH
5. (2 marks) light intensity; carbon dioxide concentration"""
STUDENTS = [
    ("Amina Wanjiku", {"1": "Photosynthesis is the process by which green plants make food using light energy. The equation is 6CO2 + 6H2O + light -> C6H12O6 + 6O2.", "2": "It happens in the chloroplast and the pigment is chlorophyll.", "3": "The light reactions produce ATP and NADPH.", "4": "The Calvin cycle fixes carbon dioxide into glucose using ATP and NADPH.", "5": "Light intensity and carbon dioxide concentration affect the rate."}),
    ("Brian Otieno", {"1": "Photosynthesis is how plants make food using light. Equation 6CO2 + 6H2O -> C6H12O6 + 6O2.", "2": "Chloroplast containing chlorophyll.", "3": "ATP and NADPH.", "4": "It fixes CO2 into glucose.", "5": "Light intensity and temperature."}),
    ("Cynthia Achieng", {"1": "Plants making food using light energy in chloroplasts; 6CO2 + 6H2O + light -> C6H12O6 + 6O2.", "2": "Chloroplast; chlorophyll.", "3": "ATP, NADPH and oxygen.", "4": "Calvin cycle fixes carbon dioxide into glucose using ATP and NADPH.", "5": "Light intensity, carbon dioxide concentration and temperature."}),
    ("David Mwangi", {"1": "Photosynthesis is plants making food.", "2": "Chlorophyll.", "3": "ATP.", "4": "It makes glucose.", "5": "Light."}),
    ("Ester Nafula", {"1": "The process where green plants use light energy to make food; equation 6CO2 + 6H2O + light -> C6H12O6 + 6O2.", "2": "Chloroplast and chlorophyll.", "3": "ATP and NADPH are produced.", "4": "Fixes carbon dioxide into glucose using ATP and NADPH.", "5": "Carbon dioxide concentration and light intensity."}),
    ("Farid Hassan", {"1": "Green plants make food using light energy; 6CO2 + 6H2O + light -> C6H12O6 + 6O2.", "2": "Chloroplast; chlorophyll pigment.", "3": "NADPH.", "4": "The Calvin cycle fixes CO2 into glucose but I forget the rest.", "5": "Light intensity and carbon dioxide concentration."}),
]
def _seed(inst, user):
    scripts = []
    for i, (name, answers) in enumerate(STUDENTS):
        scripts.append({"id": "s%d" % (i + 1), "name": name, "answers": answers, "overrides": {}})
    data = {
        "title": "Form 2 Biology - Mid-Term Script Marking",
        "paperRaw": PAPER, "schemeRaw": SCHEME,
        "paper": [{"no": i + 1, "prompt": l.split(". ", 1)[1]} for i, l in enumerate(PAPER.splitlines())],
        "scheme": _parse_scheme(SCHEME),
        "scripts": scripts,
        "controls": {"strict": 0.6, "minCoverage": 0.4, "partial": True, "stem": True,
                     "round": 0.5, "band": "8-4-4", "pass": 50, "showMissing": True},
    }
    return MarkingJob.objects.create(institution=inst, created_by=user, title=data["title"], data=data)
def _parse_scheme(text):
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        mm = re.match(r"^(\d+)[\.\)]\s*(?:\((\d+)\s*marks?\))?\s*(.*)$", line)
        if not mm:
            continue
        no = int(mm.group(1))
        marks = int(mm.group(2)) if mm.group(2) else 2
        rest = mm.group(3)
        rm = re.search(r"\((\d+)\s*marks?\)", rest)
        if rm:
            marks = int(rm.group(1))
            rest = rest.replace(rm.group(0), "")
        points = [p.strip() for p in re.split(r";|\n", rest) if p.strip()]
        out.append({"no": no, "prompt": "", "marks": marks, "points": points or [rest.strip()]})
    return out
@login_required(login_url="/accounts/login/")
def marking_page(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    inst = mem.institution if mem else None
    job = None
    if inst is not None:
        jid = request.GET.get("job")
        if jid:
            job = MarkingJob.objects.filter(id=jid, institution=inst).first()
        if job is None and not request.GET.get("new"):
            job = MarkingJob.objects.filter(institution=inst).first()
    if job is None and inst is not None and not request.GET.get("new"):
        job = _seed(inst, request.user)
    data = job.data if job else {}
    jobs = list(MarkingJob.objects.filter(institution=inst).values("id", "title")) if inst else []
    return render(request, "teacher_studio/marking.html", {
        "job_json": json.dumps({"id": str(job.id) if job else None, **data}),
        "jobs_json": json.dumps(jobs),
    })
@login_required(login_url="/accounts/login/")
def api_jobs(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    qs = MarkingJob.objects.filter(institution=mem.institution) if mem else MarkingJob.objects.none()
    out = []
    for j in qs:
        d = j.data or {}
        out.append({"id": str(j.id), "title": j.title,
                    "n": len(d.get("scripts") or []),
                    "updated": j.updated_at.isoformat()})
    return JsonResponse({"jobs": out})
@login_required(login_url="/accounts/login/")
def api_job(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    j = MarkingJob.objects.filter(id=request.GET.get("id"), institution=mem.institution).first() if mem else None
    if not j:
        return JsonResponse({"detail": "not found"}, status=404)
    return JsonResponse({"id": str(j.id), **j.data})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def api_extract(request):
    f = request.FILES.get("file")
    if not f:
        return JsonResponse({"detail": "no file"}, status=400)
    return JsonResponse({"name": f.name, "text": _extract(f)})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def api_save(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    if not mem:
        return JsonResponse({"detail": "no institution"}, status=400)
    body = json.loads(request.body or "{}")
    jid = body.get("id")
    j = MarkingJob.objects.filter(id=jid, institution=mem.institution).first() if jid else None
    if j is None:
        j = MarkingJob.objects.create(institution=mem.institution, created_by=request.user)
    j.title = body.get("title") or "Script marking"
    j.data = {k: v for k, v in body.items() if k not in ("id",)}
    j.save()
    return JsonResponse({"id": str(j.id)})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def api_delete(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    body = json.loads(request.body or "{}")
    j = MarkingJob.objects.filter(id=body.get("id"), institution=mem.institution).first() if mem else None
    if j:
        j.delete()
    return JsonResponse({"deleted": bool(j)})

@login_required(login_url="/accounts/login/")
def resource_text(request, rid):
    from apps.resources.models import LearningResource
    r = LearningResource.objects.filter(id=rid).first()
    if not r:
        return JsonResponse({"detail": "not found"}, status=404)
    text = ""
    for f in ("extracted_text", "text_content", "text", "body", "content"):
        v = getattr(r, f, None)
        if isinstance(v, str) and v.strip():
            text = v
            break
    if not text:
        for n in ("file", "upload", "file_upload", "document"):
            v = getattr(r, n, None)
            if v is not None and hasattr(v, "read"):
                text = _extract(v)
                break
    return JsonResponse({"id": str(r.id), "title": r.title, "text": text})
