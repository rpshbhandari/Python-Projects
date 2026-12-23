from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, View
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from .models import Exam, ExamAttempt, ExamQuestion, ExamAnswer


def get_open_attempt(user, exam):
    """The user's unfinished attempt at this exam, or None."""
    return ExamAttempt.objects.filter(user=user, exam=exam, end_time__isnull=True).order_by('-start_time').first()


class ExamListView(LoginRequiredMixin, ListView):
    """Display all active exams."""
    model = Exam
    template_name = "exams/exam_list.html"
    context_object_name = "exams"

    def get_queryset(self):
        return Exam.objects.filter(is_active=True)

class ExamDetailView(LoginRequiredMixin, DetailView):
    """Display details of a single exam."""
    model = Exam
    template_name = "exams/exam_detail.html"
    context_object_name = "exam"

    def get_queryset(self):
        return Exam.objects.filter(is_active=True)

class OpenExamMixin(LoginRequiredMixin):
    """Only lets the user in while the exam is active and inside its time window."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        self.exam = get_object_or_404(Exam, pk=kwargs['pk'], is_active=True)
        if not self.exam.has_started:
            messages.error(request, f"The exam '{self.exam.title}' has not started yet.")
            return redirect('exams:exam_detail', pk=self.exam.pk)
        if self.exam.has_ended:
            messages.error(request, f"The exam '{self.exam.title}' has already ended.")
            return redirect('exams:exam_results', pk=self.exam.pk)
        return super().dispatch(request, *args, **kwargs)

class StartExamView(OpenExamMixin, View):
    """Start an exam, or continue the attempt that is still open."""

    def get(self, request, pk) -> HttpResponse:
        if not self.exam.exam_questions.exists():
            messages.error(request, "This exam has no questions yet.")
            return redirect('exams:exam_detail', pk=pk)

        if not get_open_attempt(request.user, self.exam):
            ExamAttempt.objects.create(user=request.user, exam=self.exam)
        return redirect('exams:take_exam', pk=pk)

class SubmitExamView(LoginRequiredMixin, View):
    """Finish the open attempt."""

    def post(self, request, pk) -> HttpResponse:
        exam = get_object_or_404(Exam, pk=pk)
        attempt = get_open_attempt(request.user, exam)
        if attempt:
            attempt.finish()
            messages.success(request, "You have completed the exam!")
        return redirect("exams:exam_results", pk=pk)

class ExamResultsView(LoginRequiredMixin, View):
    """Show the score of the user's latest finished attempt."""

    def get(self, request, pk) -> HttpResponse:
        exam = get_object_or_404(Exam, pk=pk)

        # Time ran out during the exam: close the attempt with the answers given so far.
        open_attempt = get_open_attempt(request.user, exam)
        if open_attempt and exam.has_ended:
            open_attempt.finish()

        attempt = ExamAttempt.objects.filter(
            user=request.user, exam=exam, end_time__isnull=False
        ).order_by('-end_time').first()
        return render(request, "exams/exam_results.html", {'exam': exam, 'attempt': attempt})

class TakeExamView(OpenExamMixin, View):
    """Allow the user to answer questions for an exam."""

    def get(self, request, pk) -> HttpResponse:
        exam_attempt = get_open_attempt(request.user, self.exam)
        if not exam_attempt:
            return redirect('exams:exam_detail', pk=pk)

        # Fetch all the questions related to the exam
        questions = self.exam.exam_questions.select_related('question').order_by('id')

        # Show 1 question per page
        page_obj = Paginator(questions, 1).get_page(request.GET.get('page', 1))
        exam_question = page_obj.object_list[0] if page_obj.object_list else None
        if not exam_question:
            messages.error(request, "This exam has no questions yet.")
            return redirect('exams:exam_detail', pk=pk)

        given = exam_attempt.answers.filter(question=exam_question).first()
        return render(request, "exams/take_exam.html", {
            'exam': self.exam,
            'exam_attempt': exam_attempt,
            'page_obj': page_obj,
            'exam_question': exam_question,
            'given_answer': given.answer_text if given else None,
        })

    def post(self, request, pk) -> HttpResponse:
        exam_attempt = get_open_attempt(request.user, self.exam)
        if not exam_attempt:
            return redirect('exams:exam_detail', pk=pk)

        # Get the current question. It must belong to this exam.
        question_id = request.POST.get('question_id', '')
        if not question_id.isdecimal():
            return redirect('exams:take_exam', pk=pk)
        current_question = get_object_or_404(ExamQuestion, pk=question_id, exam=self.exam)
        position = self.exam.exam_questions.filter(id__lte=current_question.id).count()

        user_answer = request.POST.get('answer_text', '').strip()
        if not user_answer:
            messages.error(request, "Choose an answer first.")
            return redirect(f"{request.path}?page={position}")

        # Save the user's answer, replacing an earlier one to the same question
        ExamAnswer.objects.update_or_create(
            attempt=exam_attempt,
            question=current_question,
            defaults={
                'answer_text': user_answer,
                'correct': self.check_answer(current_question, user_answer),
            },
        )

        if position < self.exam.exam_questions.count():
            return redirect(f"{request.path}?page={position + 1}")

        # No more questions, mark the exam as completed
        exam_attempt.finish()
        messages.success(request, "You have completed the exam!")
        return redirect('exams:exam_results', pk=pk)

    def check_answer(self, exam_question, user_answer) -> bool:
        """Check whether the user's answer is one of the correct choices."""
        correct = exam_question.question.choices.filter(is_correct=True).values_list('text', flat=True)
        return user_answer.strip().lower() in [text.strip().lower() for text in correct]
