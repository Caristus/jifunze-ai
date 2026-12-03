from django.core.management.base import BaseCommand
from apps.resources.models import LearningResource
def _is_junk(name):
    b = (name or "").replace("\\", "/").split("/")[-1].lower()
    return (b.startswith("._") or b.startswith(".~") or b.endswith(".tmp")
            or b in (".ds_store", "thumbs.db") or "__macosx" in (name or "").lower())
def _text_field(r):
    for n in ("extracted_text", "text_content", "text", "body", "content"):
        if any(f.name == n for f in r._meta.get_fields()):
            return n
    return None
def _file_field(r):
    for n in ("file", "upload", "file_upload", "document"):
        if any(f.name == n for f in r._meta.get_fields()):
            return n
    return None
class Command(BaseCommand):
    help = "Remove AppleDouble/metadata junk records and re-extract empty PDFs quietly."
    def handle(self, *args, **options):
        removed = reextracted = 0
        for r in list(LearningResource.objects.all()):
            ff = _file_field(r)
            f = getattr(r, ff, None) if ff else None
            name = getattr(f, "name", "") or str(getattr(r, "title", ""))
            if _is_junk(name):
                try:
                    if f:
                        f.delete(save=False)
                except Exception:
                    pass
                r.delete()
                removed += 1
        try:
            import fitz
            fitz.TOOLS.mupdf_display_errors(False)
            fitz.TOOLS.mupdf_display_warnings(False)
        except Exception:
            pass
        for r in LearningResource.objects.all():
            tf = _text_field(r)
            ff = _file_field(r)
            if not tf or not ff:
                continue
            cur = getattr(r, tf, "") or ""
            f = getattr(r, ff, None)
            if cur.strip() or f is None or not getattr(f, "name", ""):
                continue
            name = f.name.lower()
            text = ""
            try:
                raw = f.read()
                if name.endswith(".pdf"):
                    import fitz
                    text = "\n".join(p.get_text() for p in fitz.open(stream=raw, filetype="pdf"))
                elif name.endswith(".docx"):
                    import io
                    import docx
                    text = "\n".join(p.text for p in docx.Document(io.BytesIO(raw)).paragraphs)
                else:
                    text = raw.decode("utf-8-sig", errors="ignore")
            except Exception:
                text = ""
            if text.strip():
                setattr(r, tf, text)
                r.save()
                reextracted += 1
        self.stdout.write(self.style.SUCCESS("tidy complete: %d junk record(s) removed, %d resource(s) re-extracted" % (removed, reextracted)))
