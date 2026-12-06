import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from .models import Account, Token, Note


def health(request):
    return JsonResponse({"status": "ok", "service": "note-vault"})


def dashboard(request):
    return render(request, "dashboard.html")


def _body(request):
    try:
        return json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return None


def _note_json(n):
    return {"id": n.id, "title": n.title, "body": n.body, "tags": n.tag_list(),
            "created_at": n.created_at.isoformat(), "updated_at": n.updated_at.isoformat()}


def _auth(request):
    h = request.headers.get("Authorization", "")
    if not h.startswith("Bearer "):
        return None
    try:
        return Token.objects.select_related("account").get(key=h[7:]).account
    except Token.DoesNotExist:
        return None


@csrf_exempt
def register(request):
    if request.method != "POST":
        return HttpResponseBadRequest("method not allowed")
    data = _body(request)
    if data is None:
        return HttpResponseBadRequest("invalid JSON")
    username = (data.get("username") or "").strip().lower()
    password = data.get("password") or ""
    if not username or len(username) < 3:
        return HttpResponseBadRequest("username must be at least 3 characters")
    if len(password) < 6:
        return HttpResponseBadRequest("password must be at least 6 characters")
    if Account.objects.filter(username=username).exists():
        return JsonResponse({"error": "username taken"}, status=409)
    acc = Account(username=username)
    acc.set_password(password)
    acc.save()
    tok = Token.issue(acc)
    return JsonResponse({"username": acc.username, "token": tok.key}, status=201)


@csrf_exempt
def login_view(request):
    if request.method != "POST":
        return HttpResponseBadRequest("method not allowed")
    data = _body(request)
    if data is None:
        return HttpResponseBadRequest("invalid JSON")
    username = (data.get("username") or "").strip().lower()
    try:
        acc = Account.objects.get(username=username)
    except Account.DoesNotExist:
        return JsonResponse({"error": "invalid credentials"}, status=401)
    if not acc.check_password(data.get("password") or ""):
        return JsonResponse({"error": "invalid credentials"}, status=401)
    tok = Token.issue(acc)
    return JsonResponse({"username": acc.username, "token": tok.key})


@csrf_exempt
def notes_collection(request):
    acc = _auth(request)
    if acc is None:
        return JsonResponse({"error": "authentication required"}, status=401)
    if request.method == "GET":
        qs = acc.notes.order_by("-updated_at")
        q = (request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(title__icontains=q) | qs.filter(body__icontains=q)
            qs = qs.filter(account=acc).order_by("-updated_at")
        tag = (request.GET.get("tag") or "").strip()
        if tag:
            qs = [n for n in qs if tag in n.tag_list()]
        return JsonResponse({"notes": [_note_json(n) for n in qs]})
    if request.method == "POST":
        data = _body(request)
        if data is None:
            return HttpResponseBadRequest("invalid JSON")
        title = (data.get("title") or "").strip()
        if not title:
            return HttpResponseBadRequest("title required")
        tags = data.get("tags") or []
        if not isinstance(tags, list):
            return HttpResponseBadRequest("tags must be a list")
        n = Note.objects.create(account=acc, title=title,
                                body=data.get("body") or "",
                                tags=", ".join(str(t).strip() for t in tags if str(t).strip()))
        return JsonResponse(_note_json(n), status=201)
    return HttpResponseBadRequest("method not allowed")


@csrf_exempt
def note_detail(request, pk):
    acc = _auth(request)
    if acc is None:
        return JsonResponse({"error": "authentication required"}, status=401)
    n = get_object_or_404(Note, pk=pk)
    if n.account_id != acc.id:
        return JsonResponse({"error": "not found"}, status=404)
    if request.method == "GET":
        return JsonResponse(_note_json(n))
    if request.method == "PUT":
        data = _body(request)
        if data is None:
            return HttpResponseBadRequest("invalid JSON")
        if "title" in data:
            title = (data.get("title") or "").strip()
            if not title:
                return HttpResponseBadRequest("title required")
            n.title = title
        if "body" in data:
            n.body = data.get("body") or ""
        if "tags" in data:
            tags = data.get("tags") or []
            if not isinstance(tags, list):
                return HttpResponseBadRequest("tags must be a list")
            n.tags = ", ".join(str(t).strip() for t in tags if str(t).strip())
        n.save()
        return JsonResponse(_note_json(n))
    if request.method == "DELETE":
        n.delete()
        return JsonResponse({"deleted": True})
    return HttpResponseBadRequest("method not allowed")
