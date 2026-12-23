from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.questions.models import Choice, Question
from .models import Exam, ExamAnswer, ExamAttempt, ExamQuestion


class ExamTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('sita')
        self.client.force_login(self.user)
        # An earlier exam makes ids and page numbers differ.
        self.other = self.make_exam('Other', ['skip'])
        self.exam = self.make_exam('Maths', ['2+2?', '3+3?'])
        self.questions = list(self.exam.exam_questions.order_by('id'))
        self.take = reverse('exams:take_exam', args=[self.exam.pk])
        self.results = reverse('exams:exam_results', args=[self.exam.pk])

    def make_exam(self, title, questions, start=-1, end=1):
        now = timezone.now()
        exam = Exam.objects.create(title=title, start_time=now + timedelta(hours=start), end_time=now + timedelta(hours=end))
        for text in questions:
            question = Question.objects.create(text=text, question_type='MCQ')
            Choice.objects.create(question=question, text='Right', is_correct=True)
            Choice.objects.create(question=question, text='Wrong')
            ExamQuestion.objects.create(exam=exam, question=question)
        return exam

    def start(self, exam=None):
        return self.client.get(reverse('exams:start_exam', args=[(exam or self.exam).pk]))

    def answer(self, question, text):
        return self.client.post(self.take, {'question_id': question.pk, 'answer_text': text})

    def test_take_an_exam(self):
        self.assertRedirects(self.start(), self.take)
        self.assertContains(self.client.get(self.take), '2+2?')
        response = self.answer(self.questions[0], 'Right')
        self.assertRedirects(response, self.take + '?page=2')
        self.assertContains(self.client.get(self.take + '?page=2'), '3+3?')
        self.assertRedirects(self.answer(self.questions[1], 'Wrong'), self.results)
        self.assertContains(self.client.get(self.results), '50%')
        self.assertIn('50%', str(ExamAttempt.objects.get()))

    def test_starting_twice_continues_the_same_attempt(self):
        self.start()
        self.start()
        self.assertEqual(ExamAttempt.objects.count(), 1)

    def test_changing_an_answer_replaces_it(self):
        self.start()
        self.answer(self.questions[0], 'Right')
        self.answer(self.questions[0], 'Wrong')
        self.assertFalse(ExamAnswer.objects.get().correct)

    def test_submit_early(self):
        self.start()
        self.answer(self.questions[0], 'Right')
        response = self.client.post(reverse('exams:submit_exam', args=[self.exam.pk]))
        self.assertRedirects(response, self.results)
        self.assertIsNotNone(ExamAttempt.objects.get().end_time)

    def test_empty_or_foreign_answers_are_refused(self):
        self.start()
        self.assertRedirects(self.answer(self.questions[0], ''), self.take + '?page=1')
        foreign = self.other.exam_questions.get()
        self.assertEqual(self.answer(foreign, 'Right').status_code, 404)
        self.assertEqual(ExamAnswer.objects.count(), 0)

    def test_exam_that_has_not_started(self):
        exam = self.make_exam('Later', ['x'], start=1, end=2)
        detail = reverse('exams:exam_detail', args=[exam.pk])
        self.assertRedirects(self.start(exam), detail)
        self.assertRedirects(self.client.get(reverse('exams:take_exam', args=[exam.pk])), detail)
        self.assertContains(self.client.get(detail), 'Exam not started yet')
        self.assertEqual(ExamAttempt.objects.count(), 0)

    def test_answers_after_the_end_do_not_count(self):
        self.start()
        self.exam.end_time = timezone.now() - timedelta(seconds=1)
        self.exam.save()
        self.assertRedirects(self.answer(self.questions[0], 'Right'), self.results)
        self.assertEqual(ExamAnswer.objects.count(), 0)
        self.assertEqual(ExamAttempt.objects.get().end_time, self.exam.end_time)

    def test_inactive_and_empty_exams(self):
        empty = self.make_exam('Empty', [])
        self.assertRedirects(self.start(empty), reverse('exams:exam_detail', args=[empty.pk]))
        self.exam.is_active = False
        self.exam.save()
        self.assertEqual(self.start().status_code, 404)

    def test_login_is_required(self):
        self.client.logout()
        for name in ('exam_detail', 'start_exam', 'take_exam', 'exam_results'):
            self.assertEqual(self.client.get(reverse(f'exams:{name}', args=[self.exam.pk])).status_code, 302)
