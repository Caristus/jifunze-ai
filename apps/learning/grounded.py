import html as _html
import json
import re
import urllib.parse
import urllib.request
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from apps.institutions.models import Membership
from apps.learning.models import GroundedMessage, GroundedThread
STOP = set("a an the of and or in on for to with is are was were be been being it its this that these those as at by from into about than then so such can could will would may might not no yes you your we our they their he she his her i me my what which who how why when where".split())
GENERIC = set("table figure fig diagram graph chart question questions state explain define describe use using used find show calculate work answer answers marks mark paper test exam note notes page section term year grade form class lesson example examples following given above below value values unit units data item items part parts step steps solution solved requires require periodic".split()) - {"periodic"}
CACHE = {}
UA = {"User-Agent": "JIFUNZE-AI-Companion/1.0 (school pilot)"}
EXAM = {"cambridge igcse": ("IGCSE", "Cambridge IGCSE"), "8-4-4": ("KCSE", "Kenya KCSE"), "cbc/cbe": ("CBC", "Kenya CBC")}
DEFAULT_SUBJECTS = ["Chemistry", "Biology", "Physics", "Mathematics", "Integrated Science", "English", "Kiswahili", "Literature in English", "History", "Geography", "CRE", "IRE", "Business Studies", "Accounting", "Commerce", "Economics", "Computer Studies / ICT", "Agriculture", "Home Science", "Art & Design", "Music", "Physical Education", "Environmental Science", "Psychology", "Sociology", "Statistics", "French", "German"]
DEFAULT_CURRICULA = ["CBC/CBE", "8-4-4", "Cambridge IGCSE", "Cambridge O-Level", "Cambridge AS & A Level", "IB Diploma", "Pearson Edexcel"]
DEFAULT_GRADES = ["PP1", "PP2", "Grade 4", "Grade 5", "Grade 6", "Grade 7", "Grade 8", "Grade 9", "Grade 10", "Grade 11", "Grade 12", "Year 7", "Year 8", "Year 9", "Year 10", "Year 11", "Year 12", "Year 13", "Form 1", "Form 2", "Form 3", "Form 4"]
def _stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w
def _words(s):
    return re.findall(r"[a-z0-9]+", (s or "").lower())
def _toks(s):
    return [_stem(t) for t in _words(s) if t not in STOP and t not in GENERIC and len(t) > 2]
def _attr(obj, names):
    for n in names:
        v = getattr(obj, n, None)
        if v not in (None, ""):
            return v
    return None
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
def _file_text(f):
    try:
        name = (getattr(f, "name", "") or "").lower()
        if _is_junk(name):
            return ""
        raw = f.read()
        if name.endswith(".pdf"):
            import fitz
            _silence_mupdf()
            return "\n".join(p.get_text() for p in fitz.open(stream=raw, filetype="pdf"))
        if name.endswith(".docx"):
            import io
            import docx
            return "\n".join(p.text for p in docx.Document(io.BytesIO(raw)).paragraphs)
        return raw.decode("utf-8-sig", errors="ignore")
    except Exception:
        return ""
def _resource_text(r):
    t = _attr(r, ("extracted_text", "text_content", "text", "body", "content"))
    if isinstance(t, str) and t.strip():
        return t
    f = _attr(r, ("file", "upload", "file_upload", "document"))
    if f is not None and hasattr(f, "read"):
        return _file_text(f)
    return ""
def _index(inst_id):
    from apps.resources.models import LearningResource
    qs = LearningResource.objects.all()
    if inst_id and any(f.name == "institution" for f in LearningResource._meta.get_fields()):
        qs = qs.filter(institution_id=inst_id)
    if any(f.name == "status" for f in LearningResource._meta.get_fields()):
        qs = qs.exclude(status="rejected")
    elif any(f.name == "approved" for f in LearningResource._meta.get_fields()):
        qs = qs.filter(approved=True)
    key = (inst_id, qs.count(), max([r.id for r in qs[:200]] or [0]))
    if key in CACHE:
        return CACHE[key]
    docs, sents, seen_text = [], [], set()
    for r in list(qs)[:60]:
        text = _resource_text(r)
        if not text.strip():
            continue
        di = len(docs)
        docs.append({
            "title": str(_attr(r, ("title", "name")) or "Untitled"),
            "subject": str(_attr(r, ("subject",)) or ""),
            "curriculum": str(_attr(r, ("curriculum",)) or ""),
            "grade": str(_attr(r, ("grade", "level")) or ""),
        })
        for s in re.split(r"(?<=[.!?])\s+", text):
            s = s.strip()
            norm = re.sub(r"\s+", " ", s.lower())
            if 25 < len(s) < 420 and norm not in seen_text:
                seen_text.add(norm)
                sents.append({"d": di, "text": s, "low": norm, "toks": _toks(s)})
            if len(sents) > 6000:
                break
    df = {}
    for s in sents:
        for t in set(s["toks"]):
            df[t] = df.get(t, 0) + 1
    import math
    n = max(1, len(sents))
    idf = {t: math.log(1 + n / (1 + c)) for t, c in df.items()}
    CACHE[key] = {"docs": docs, "sents": sents, "idf": idf}
    return CACHE[key]
def _phrases(query):
    ws = [x for x in _words(query) if x not in STOP]
    return ["%s %s" % (ws[i], ws[i + 1]) for i in range(len(ws) - 1)]
def _search(idx, query, curriculum, grade, subject):
    sents = idx["sents"]
    if subject and subject not in ("", "All subjects"):
        keep = [i for i, d in enumerate(idx["docs"]) if d["subject"].lower() == subject.lower()]
        if keep:
            allow = set(keep)
            sents = [s for s in idx["sents"] if s["d"] in allow]
    qt = _toks(query)
    phrases = _phrases(query)
    scored = []
    for i, s in enumerate(sents):
        st = set(s["toks"])
        hits = [t for t in qt if t in st]
        ph = [p for p in phrases if p in s["low"]]
        if not hits and not ph:
            continue
        sc = sum(idx["idf"].get(t, 1.0) for t in hits) / (len(s["toks"]) ** 0.5 + 1.0)
        sc += 1.5 * len(hits) / max(1, len(qt))
        cov = len(hits) / max(1, len(qt))
        if ph:
            sc += 4.0 * len(ph)
            pw = sum(len(p.split()) for p in ph)
            cov = max(cov, min(1.0, pw / max(1, len(qt))))
        d = idx["docs"][s["d"]]
        if curriculum and curriculum.lower() in d["curriculum"].lower():
            sc += 0.8
        if grade and grade.lower() in d["grade"].lower():
            sc += 0.5
        scored.append({"sc": sc, "i": i, "cov": cov, "hits": hits, "ph": ph, "s": s})
    scored.sort(key=lambda x: -x["sc"])
    return scored, qt
def _get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=6) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))
def _clean(s):
    return _html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()
def _web(query, subject, curriculum, grade):
    q = " ".join([x for x in (query, subject if subject not in ("", "All subjects") else "", curriculum, grade) if x])
    out, seen = [], set()
    def add(title, url, snippet, engine):
        if not url or url in seen or not snippet:
            return
        seen.add(url)
        out.append({"kind": "web", "title": (title or "Source")[:70], "url": url, "snippet": snippet[:300], "engine": engine})
    try:
        wres = _get_json("https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch="
                         + urllib.parse.quote(q) + "&srprop=snippet&srlimit=3&format=json")
        for it in (wres.get("query", {}).get("search", []) or [])[:2]:
            add(it.get("title"), "https://en.wikipedia.org/?curid=%s" % it.get("pageid"), _clean(it.get("snippet")), "Wikipedia")
    except Exception:
        pass
    try:
        d = _get_json("https://api.duckduckgo.com/?q=" + urllib.parse.quote(q) + "&format=json&no_html=1&skip_disambig=1")
        if d.get("AbstractText"):
            add(d.get("Heading") or "Overview", d.get("AbstractURL") or "", d.get("AbstractText"), "DuckDuckGo")
        for t in (d.get("RelatedTopics") or [])[:6]:
            if len(out) >= 4:
                break
            if t.get("Text"):
                add((t.get("Text") or "").split(" - ")[0][:60], t.get("FirstURL") or "", t.get("Text"), "DuckDuckGo")
            else:
                for sub in (t.get("Topics") or [])[:2]:
                    if len(out) >= 4:
                        break
                    if sub.get("Text"):
                        add((sub.get("Text") or "").split(" - ")[0][:60], sub.get("FirstURL") or "", sub.get("Text"), "DuckDuckGo")
    except Exception:
        pass
    return out[:4]
def _exam_note(curriculum, grade, subject):
    code, name = EXAM.get((curriculum or "").lower(), ("national", curriculum or "your curriculum"))
    return "Pitched at %s %s: expect %s (%s) style questioning - definition first, then mechanism, then one worked example." % (
        grade or "your grade", subject or "", name, code)
def _compose(idx, scored, qt, query, mode, allow_general, web, exam_note, allow_web, subject):
    top = scored[0] if scored else None
    union = set()
    for e in scored[:6]:
        union.update(e["hits"])
    union_cov = len(union) / max(1, len(qt))
    ok = bool(top) and top["sc"] >= 2.2 and (top["cov"] >= 0.5 or union_cov >= 0.6 or top["ph"])
    matched_terms = []
    seenw = set()
    for w in _words(query):
        st = _stem(w)
        if st in union and st not in seenw and w not in STOP and w not in GENERIC:
            seenw.add(st)
            matched_terms.append(w)
    if not ok:
        closest, seen = [], set()
        for e in scored[:12]:
            d = idx["docs"][e["s"]["d"]]
            if d["title"] not in seen:
                seen.add(d["title"])
                closest.append(d)
            if len(closest) >= 3:
                break
        scope = (" in your approved %s materials" % subject) if subject not in ("", "All subjects") else " in your approved materials"
        lines = ["### Not found%s" % scope, "",
                 "I could not ground an answer to **%s**%s, so I will not guess. Weak or single-word overlaps (like \u201ctable\u201d in \u201cperiodic table\u201d) are ignored on purpose." % (query, scope), ""]
        if closest:
            lines.append("Closest approved resources:")
            lines += ["- %s%s" % (d["title"], (" (%s)" % " · ".join([x for x in (d["subject"], d["curriculum"], d["grade"]) if x])) if any((d["subject"], d["curriculum"], d["grade"])) else "") for d in closest]
            lines += ["", "Tip: set the subject filter to \u201cAll subjects\u201d, or use the exact wording from your notes."]
        else:
            lines.append("No approved %s resources with readable text are available yet. Upload and approve notes in Teacher Studio, then ask again." % (subject or "subject"))
        if web:
            lines += ["", "### From the open web (cross-check with your syllabus)", ""]
            lines += ["- **%s** — %s [w%d]" % (s["title"], s["snippet"], i + 1) for i, s in enumerate(web)]
        elif allow_web:
            lines += ["", "_Open web unavailable right now - answer stays school-grounded._"]
        if allow_general:
            lines += ["", "### General study guidance (not sourced from your school)", "",
                      "Work in this order: (1) state the definition in one sentence, (2) list the key parts or steps, (3) give one real-life example, (4) link it to a past-paper question."]
        lines += ["", "_" + exam_note + "_"]
        return {"matched": False, "grounding": 0.0, "markdown": "\n".join(lines), "key_points": [], "sources": [], "matched_terms": matched_terms}
    picks, seen_src, sources, seen_sent = [], {}, [], set()
    for e in scored:
        norm = e["s"]["low"]
        if norm in seen_sent:
            continue
        seen_sent.add(norm)
        d = idx["docs"][e["s"]["d"]]
        if d["title"] not in seen_src:
            seen_src[d["title"]] = len(sources) + 1
            sources.append({"kind": "school", "title": d["title"], "meta": " · ".join([x for x in (d["subject"], d["curriculum"], d["grade"]) if x])})
        picks.append((e["s"], seen_src[d["title"]], e))
        if len(picks) >= (3 if mode == "simple" else 5):
            break
    ground = min(1.0, (top["sc"] / 6.0) * (0.5 + 0.5 * union_cov))
    key_points = [p[0]["text"] for p in picks[:4]]
    def web_block():
        if not web:
            return ("\n\n_Open web unavailable right now - answer stays school-grounded._" if allow_web else "")
        return "\n\n### From the open web (cross-check with your syllabus)\n\n" + "\n".join(
            "- **%s** — %s [w%d]" % (s["title"], s["snippet"], i + 1) for i, s in enumerate(web))
    if mode == "web":
        md = "### Open-web context: %s\n\n" % query
        md += ("\n".join("- **%s** — %s [w%d]" % (s["title"], s["snippet"], i + 1) for i, s in enumerate(web)) if web else "_Open web unavailable right now._")
        md += "\n\n**Your school's key points on this**\n\n" + "\n".join("- %s [%d]" % (k, i + 1) for i, k in enumerate(key_points))
    elif mode == "points":
        md = "### Key points: %s\n\n" % query + "\n".join("- %s [%d]" % (p[0]["text"], p[1]) for p in picks) + web_block()
    elif mode == "simple":
        md = "### %s - in simple terms\n\n" % query
        md += "\n\n".join("- %s [%d]" % (re.split(r"[;,]", p[0]["text"])[0].strip(), p[1]) for p in picks[:3])
        md += "\n\nIn one line: " + re.split(r"[;.]", picks[0][0]["text"])[0].strip().lower() + "." + web_block()
    elif mode == "exam":
        s = picks[0][0]
        words = [x for x in re.findall(r"[A-Za-z]{5,}", s["text"]) if _stem(x.lower()) in set(s["toks"])]
        blank = max(words, key=len) if words else "term"
        md = "### Exam-style question\n\n**Q1.** Define / explain the role of *%s* in this topic, and give one example. *(3 marks)*\n\n" % blank
        md += "**Mark scheme**\n\n" + "\n".join("- %s [%d]" % (p[0]["text"], p[1]) for p in picks[:3])
        pq = urllib.parse.quote("%s %s past papers" % (query, exam_note.split("expect ")[1].split(" style")[0]))
        md += "\n\n**Further practice:** [Search the open web for past-paper style questions](https://duckduckgo.com/?q=%s)" % pq
    else:
        md = "### What your approved materials say\n\n"
        md += " ".join("%s [%d]" % (p[0]["text"], p[1]) for p in picks)
        md += "\n\n**Key points**\n\n" + "\n".join("- %s" % k for k in key_points)
        paper = [s for s in sources if re.search(r"(qp|test|exam|paper|mark scheme)", s["title"], re.I)]
        if paper:
            md += "\n\n**Exam angle:** %s contains past-paper style questions on this - open it in My Library for worked practice." % paper[0]["title"]
        md += web_block()
    md += "\n\n_" + exam_note + "_"
    return {"matched": True, "grounding": round(ground, 2), "markdown": md, "key_points": key_points,
            "sources": sources, "matched_terms": matched_terms}
@csrf_exempt
@login_required(login_url="/accounts/login/")
def ask(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    inst_id = mem.institution_id if mem else None
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    query = (body.get("message") or "").strip()
    mode = body.get("mode") or "answer"
    subject = body.get("subject") or ""
    curriculum = body.get("curriculum") or ""
    grade = body.get("grade") or ""
    allow_general = bool(body.get("allow_general"))
    allow_web = bool(body.get("allow_web", True))
    if not query:
        return JsonResponse({"detail": "empty question"}, status=400)
    tid = body.get("thread_id")
    thread = GroundedThread.objects.filter(id=tid, user=request.user).first() if tid else None
    if thread is None:
        thread = GroundedThread.objects.create(user=request.user, institution_id=inst_id,
                                               title=query[:60], subject=subject, curriculum=curriculum, grade=grade)
    GroundedMessage.objects.create(thread=thread, role="user", content_md=query)
    idx = _index(inst_id)
    scored, qt = _search(idx, query, curriculum, grade, subject)
    web = _web(query, subject, curriculum, grade) if allow_web else []
    exam_note = _exam_note(curriculum, grade, subject)
    res = _compose(idx, scored, qt, query, mode, allow_general, web, exam_note, allow_web, subject)
    stored = list(res["sources"]) + list(web)
    GroundedMessage.objects.create(thread=thread, role="assistant", content_md=res["markdown"],
                                   sources=stored, grounding=res["grounding"],
                                   matched=res["matched"], mode=mode)
    thread.save()
    return JsonResponse({"thread_id": thread.id, "web": web, "exam_note": exam_note, **res})
@login_required(login_url="/accounts/login/")
def options(request):
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    inst_id = mem.institution_id if mem else None
    from apps.resources.models import LearningResource
    qs = LearningResource.objects.all()
    if inst_id and any(f.name == "institution" for f in LearningResource._meta.get_fields()):
        qs = qs.filter(institution_id=inst_id)
    def distinct(field):
        vals = set()
        for r in qs.values_list(field, flat=True):
            if r:
                vals.add(str(r).strip())
        return sorted(vals)
    subjects = distinct("subject") if any(f.name == "subject" for f in LearningResource._meta.get_fields()) else []
    curricula = distinct("curriculum") if any(f.name == "curriculum" for f in LearningResource._meta.get_fields()) else []
    grades = distinct("grade") if any(f.name == "grade" for f in LearningResource._meta.get_fields()) else []
    def merge(a, b):
        out = list(a)
        for x in b:
            if x not in out:
                out.append(x)
        return out
    return JsonResponse({"subjects": merge(subjects, DEFAULT_SUBJECTS),
                         "curricula": merge(curricula, DEFAULT_CURRICULA),
                         "grades": merge(grades, DEFAULT_GRADES)})
@login_required(login_url="/accounts/login/")
def threads(request):
    qs = GroundedThread.objects.filter(user=request.user)[:40]
    out = []
    for t in qs:
        msgs = t.messages.all()
        last = msgs.last()
        matched = sum(1 for m in msgs if m.role == "assistant" and m.matched)
        web = sum(1 for m in msgs if m.role == "assistant"
                  and any((s or {}).get("kind") == "web" for s in (m.sources or [])))
        out.append({
            "id": t.id, "title": t.title, "subject": t.subject,
            "curriculum": t.curriculum, "grade": t.grade,
            "n": msgs.count(), "matched": matched, "web": web,
            "preview": ((last.content_md or "")[:90] if last else ""),
            "updated": t.updated_at.isoformat(),
        })
    return JsonResponse({"threads": out})
@login_required(login_url="/accounts/login/")
def thread_detail(request, tid):
    t = GroundedThread.objects.filter(id=tid, user=request.user).first()
    if not t:
        return JsonResponse({"detail": "not found"}, status=404)
    return JsonResponse({"thread": {"id": t.id, "title": t.title, "subject": t.subject,
                                    "curriculum": t.curriculum, "grade": t.grade},
                         "messages": [{"id": m.id, "role": m.role, "markdown": m.content_md,
                                       "sources": m.sources, "grounding": m.grounding,
                                       "matched": m.matched, "mode": m.mode, "feedback": m.feedback} for m in t.messages.all()]})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def thread_delete(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    GroundedThread.objects.filter(id=body.get("id"), user=request.user).delete()
    return JsonResponse({"deleted": True})
@csrf_exempt
@login_required(login_url="/accounts/login/")
def feedback(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    fb = body.get("fb")
    if fb not in ("up", "down"):
        return JsonResponse({"detail": "bad feedback"}, status=400)
    m = GroundedMessage.objects.filter(id=body.get("id"), thread__user=request.user).first()
    if not m:
        return JsonResponse({"detail": "not found"}, status=404)
    m.feedback = fb
    m.save()
    return JsonResponse({"saved": fb})

@csrf_exempt
@login_required(login_url="/accounts/login/")
def thread_rename(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    t = GroundedThread.objects.filter(id=body.get("id"), user=request.user).first()
    if not t:
        return JsonResponse({"detail": "not found"}, status=404)
    title = (body.get("title") or "").strip()[:60]
    if title:
        t.title = title
        t.save()
    return JsonResponse({"renamed": True, "title": t.title})
