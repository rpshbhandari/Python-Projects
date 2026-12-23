from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import models


# Create your views here.

def home(request) -> HttpResponse:
    return render(request, 'home.html')

def signup(request) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('home')

    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        auth_login(request, form.save())
        return redirect('home')
    return render(request, 'signup.html', {'form': form})


def quiz_list(request) -> HttpResponse:
    quizzes = models.Quiz.objects.filter(is_active=True)
    return render(request, 'quiz_list.html', {'quiz_list': quizzes})


@login_required
def quiz_detail(request, quiz_id) -> HttpResponse:
    quiz = get_object_or_404(models.Quiz, id=quiz_id, is_active=True)
    return render(request, 'quiz_detail.html', {'quiz': quiz})

@login_required
def start_quiz(request, quiz_id) -> HttpResponse:
    quiz = get_object_or_404(models.Quiz, id=quiz_id, is_active=True)

    # Continue the user's attempt if there is one
    attempt, _ = models.Attempt.objects.get_or_create(user=request.user, quiz=quiz)
    return redirect('quiz_question', attempt_id=attempt.id)

@login_required
def quiz_question(request, attempt_id) -> HttpResponse:
    attempt = get_object_or_404(models.Attempt, id=attempt_id, user=request.user)
    answered_questions = attempt.answers.values_list('question_id', flat=True)
    question = attempt.quiz.questions.exclude(id__in=answered_questions).order_by('id').first()

    if not question:
        return redirect('quiz_result', attempt_id=attempt.id)

    return render(request, 'quiz_question.html', {'question': question, 'attempt': attempt})

@login_required
@require_POST
def submit_answer(request, attempt_id, question_id) -> HttpResponse:
    attempt = get_object_or_404(models.Attempt, id=attempt_id, user=request.user)
    question = get_object_or_404(models.Question, id=question_id, quiz=attempt.quiz)

    if question.question_type == 'MCQ':
        choice_id = request.POST.get('choice', '')
        choice = question.choices.filter(id=choice_id).first() if choice_id.isdecimal() else None
        answer = {'selected_choice': choice} if choice else None
    else:
        text = request.POST.get('answer', '').strip()
        answer = {'text_answer': text} if text else None

    # Nothing chosen: the same question is shown again.
    if answer:
        with transaction.atomic():
            # The first answer counts. Sending the form again changes nothing.
            models.Answer.objects.get_or_create(attempt=attempt, question=question, defaults=answer)
            attempt.update_score()

    return redirect('quiz_question', attempt_id=attempt.id)


@login_required
def quiz_result(request, attempt_id) -> HttpResponse:
    attempt = get_object_or_404(models.Attempt, id=attempt_id, user=request.user)
    return render(request, 'quiz_result.html', {
        'attempt': attempt,
        'total_questions': attempt.quiz.questions.count(),
    })

@login_required
def results(request) -> HttpResponse:
    attempts = models.Attempt.objects.filter(user=request.user).select_related('quiz').order_by('-completed_at')
    return render(request, 'results.html', {'attempts': attempts})

def leaderboard(request, quiz_id) -> HttpResponse:
    quiz = get_object_or_404(models.Quiz, id=quiz_id, is_active=True)
    attempts = models.Attempt.objects.filter(quiz=quiz).select_related('user').order_by('-score', 'completed_at')[:10]
    return render(request, 'leaderboard.html', {'quiz': quiz, 'leaderboard': attempts})
