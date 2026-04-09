from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.contrib import messages
from decimal import Decimal, InvalidOperation

from .models import MockTest, Attempt, Response
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.files.base import ContentFile
import base64


def _save_responses_from_post(attempt, questions, post_data):
    """Save answers + optional explanation for each question."""
    for q in questions:
        exp = (post_data.get(f"exp_{q.id}") or "").strip()

        if q.qtype == "MCQ":
            ans = (post_data.get(f"q_{q.id}") or "").strip()  # A/B/C/D or ""
            Response.objects.update_or_create(
                attempt=attempt,
                question=q,
                defaults={
                    "selected_mcq": ans,
                    "typed_num": None,
                    "explanation": exp
                }
            )
        else:
            raw = (post_data.get(f"q_{q.id}") or "").strip()
            typed_val = None
            if raw:
                try:
                    typed_val = Decimal(raw)
                except (InvalidOperation, ValueError):
                    typed_val = None

            Response.objects.update_or_create(
                attempt=attempt,
                question=q,
                defaults={
                    "typed_num": typed_val,
                    "selected_mcq": "",
                    "explanation": exp
                }
            )


def _evaluate_attempt(attempt):
    """Calculate score + mark correctness + store in attempt."""
    mock = attempt.mock
    questions = mock.questions.order_by("order")
    resp_map = {r.question_id: r for r in Response.objects.filter(attempt=attempt)}

    score = Decimal("0")
    max_score = Decimal("0")

    for q in questions:
        max_score += q.marks
        r = resp_map.get(q.id)

        if not r:
            continue

        # Reset evaluation fields
        r.is_correct = False
        r.marks_awarded = Decimal("0")

        if q.qtype == "MCQ":
            if r.selected_mcq and r.selected_mcq == q.correct_mcq:
                r.is_correct = True
                r.marks_awarded = q.marks
                score += q.marks
            elif r.selected_mcq:
                # Negative marking
                neg = q.marks * Decimal(str(mock.neg_mcq_ratio))
                r.is_correct = False
                r.marks_awarded = -neg
                score -= neg

        else:  # NUM
            if r.typed_num is not None and q.correct_num is not None:
                diff = abs(r.typed_num - q.correct_num)
                if diff <= q.tolerance:
                    r.is_correct = True
                    r.marks_awarded = q.marks
                    score += q.marks

        r.save()

    attempt.score = score
    attempt.submitted_at = timezone.now()
    attempt.is_submitted = True
    attempt.save()

    return score, max_score


@login_required
def user_dashboard(request):
    mocks = MockTest.objects.filter(is_active=True).order_by("-id")

    # unfinished attempts map
    pending = Attempt.objects.filter(user=request.user, is_submitted=False)
    pending_map = {a.mock_id: a for a in pending}

    return render(request, "mocks/user_dashboard.html", {
        "mocks": mocks,
        "pending_map": pending_map
    })



@login_required
def start_mock(request, mock_id):
    mock = get_object_or_404(MockTest, id=mock_id, is_active=True)

    # If any unfinished attempt exists, resume it
    existing = Attempt.objects.filter(user=request.user, mock=mock, is_submitted=False).order_by("-started_at").first()
    if existing:
        return redirect("take_mock", attempt_id=existing.id)

    # Otherwise create new attempt
    attempt = Attempt.objects.create(user=request.user, mock=mock)
    return redirect("take_mock", attempt_id=attempt.id)



@login_required
def take_mock(request, attempt_id):
    attempt = get_object_or_404(Attempt, id=attempt_id, user=request.user)
    mock = attempt.mock

    # If already submitted -> result
    if attempt.is_submitted:
        return redirect("attempt_result", attempt_id=attempt.id)

    # Timer calc
    total_seconds = mock.duration_minutes * 60
    elapsed = timezone.now() - attempt.started_at
    remaining_seconds = total_seconds - int(elapsed.total_seconds())
    if remaining_seconds < 0:
        remaining_seconds = 0

    questions = mock.questions.order_by("order")

    if request.method == "POST":
        action = request.POST.get("action", "save")  # save / submit

        _save_responses_from_post(attempt, questions, request.POST)

        # If time over OR action submit -> evaluate and redirect
        if action == "submit" or remaining_seconds == 0:
            _evaluate_attempt(attempt)
            return redirect("attempt_result", attempt_id=attempt.id)

        messages.success(request, "Saved ✅")

    # Always fetch latest responses
    resp_map = {r.question_id: r for r in Response.objects.filter(attempt=attempt)}

    return render(request, "mocks/take_mock.html", {
        "attempt": attempt,
        "mock": mock,
        "questions": questions,
        "resp_map": resp_map,
        "remaining_seconds": remaining_seconds,
    })


@login_required
def attempt_result(request, attempt_id):
    attempt = get_object_or_404(Attempt, id=attempt_id, user=request.user)
    qs = attempt.mock.questions.order_by("order")
    resp_map = {r.question_id: r for r in Response.objects.filter(attempt=attempt)}

    max_score = sum([q.marks for q in qs]) if qs else 0

    responses = Response.objects.filter(attempt=attempt)
    attempted = responses.exclude(selected_mcq="").exclude(typed_num=None).count()
    correct = responses.filter(is_correct=True).count()
    wrong = responses.filter(is_correct=False).exclude(selected_mcq="").exclude(typed_num=None).count()

    neg_marks = sum([float(r.marks_awarded) for r in responses if float(r.marks_awarded) < 0])
    accuracy = (correct / attempted * 100) if attempted else 0


    return render(request, "mocks/result.html", {
        "attempt": attempt,
        "questions": qs,
        "resp_map": resp_map,
        "max_score": max_score,
        "attempted": attempted,
        "correct": correct,
        "wrong": wrong,
        "neg_marks": neg_marks,
        "accuracy": accuracy,

    })


@login_required
def attempt_history(request):
    attempts = Attempt.objects.filter(user=request.user, is_submitted=True).order_by("-submitted_at")
    return render(request, "mocks/history.html", {"attempts": attempts})


@require_POST
@login_required
def paste_question_image(request):
    """
    Accepts base64 image via AJAX and returns uploaded file URL + name.
    """
    data_url = request.POST.get("image")
    if not data_url:
        return JsonResponse({"ok": False, "error": "No image provided"}, status=400)

    # Expected: data:image/png;base64,xxxx
    try:
        header, b64 = data_url.split(",", 1)
        ext = header.split(";")[0].split("/")[1]  # png/jpeg
        img_bytes = base64.b64decode(b64)
    except Exception:
        return JsonResponse({"ok": False, "error": "Invalid image data"}, status=400)

    filename = f"paste_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{ext}"

    # Save into media/questions/
    from .models import Question
    # We'll create a temporary file path, return it. Actual linking happens via JS to current form.
    # Just store file in media via Django storage:
    from django.core.files.storage import default_storage
    path = default_storage.save(f"questions/{filename}", ContentFile(img_bytes))
    file_url = default_storage.url(path)

    return JsonResponse({"ok": True, "url": file_url, "path": path})