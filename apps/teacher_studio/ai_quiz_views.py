import json
import random
import re
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from apps.institutions.models import Membership
from apps.resources.models import LearningResource
def _sentences(inst_id, topic):
    qs = LearningResource.objects.all()
    if inst_id and any(f.name == "institution" for f in LearningResource._meta.get_fields()):
        qs = qs.filter(institution_id=inst_id)
    toks = [t for t in re.findall(r"[a-z0-9]+", topic.lower()) if len(t) > 3]
    out = []
    for r in qs[:40]:
        text = ""
        for f in ("extracted_text", "text_content", "text", "body", "content"):
            v = getattr(r, f, None)
            if isinstance(v, str) and v.strip():
                text = v
                break
        if not text:
            continue
        for s in re.split(r"(?<=[.!?])\s+", text):
            s = s.strip()
            low = s.lower()
            if 40 < len(s) < 300 and sum(1 for t in toks if t in low) >= 1:
                out.append({"text": s, "title": r.title})
    return out[:40]
@csrf_exempt
@login_required(login_url="/accounts/login/")
def ai_generate_quiz(request):
    try:
        body = json.loads(request.body or "{}")
    except Exception:
        body = {}
    topic = (body.get("topic") or "").strip()
    n = max(1, min(10, int(body.get("n_questions") or 5)))
    if not topic:
        return JsonResponse({"detail": "topic required"}, status=400)
    mem = Membership.objects.filter(user=request.user, is_active=True).first()
    pool = _sentences(mem.institution_id if mem else None, topic)
    if not pool:
        return JsonResponse({"detail": "no approved material matches this topic", "questions": []})
    rng = random.Random(topic)
    words = list({w for s in pool for w in re.findall(r"[A-Za-z]{6,}", s["text"])})
    questions, sources = [], []
    for i in range(min(n, len(pool))):
        s = pool[i % len(pool)]
        cand = [w for w in re.findall(r"[A-Za-z]{6,}", s["text"])]
        answer = max(cand, key=len) if cand else topic
        distractors = [w for w in words if w.lower() != answer.lower()][:20]
        rng.shuffle(distractors)
        opts = [answer] + distractors[:3]
        rng.shuffle(opts)
        questions.append({"no": i + 1,
                          "question": s["text"].replace(answer, "______"),
                          "options": opts, "correct": opts.index(answer), "marks": 1,
                          "explanation": s["text"]})
        if s["title"] not in sources:
            sources.append(s["title"])
    return JsonResponse({"topic": topic, "questions": questions,
                         "total_marks": len(questions), "sources": sources})
