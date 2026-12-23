from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Answer, Attempt, Choice, Question, Quiz


class QuizTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('sita', password='pass-for-tests')
        self.quiz = Quiz.objects.create(title='Capitals', description='d', category='Geography')
        self.question = Question.objects.create(quiz=self.quiz, text='Capital of Nepal?')
        self.right = Choice.objects.create(question=self.question, text='Kathmandu', is_correct=True)
        self.wrong = Choice.objects.create(question=self.question, text='Pokhara')

    def start(self):
        self.client.force_login(self.user)
        self.client.get(reverse('start_quiz', args=[self.quiz.id]))
        return Attempt.objects.get(user=self.user, quiz=self.quiz)

    def submit(self, attempt, **data):
        return self.client.post(reverse('submit_answer', args=[attempt.id, self.question.id]), data)

    def test_every_page_opens(self):
        pages = [reverse(name) for name in ('home', 'login', 'signup', 'quiz', 'quiz_list')]
        pages.append(reverse('leaderboard', args=[self.quiz.id]))
        for page in pages:
            self.assertEqual(self.client.get(page).status_code, 200, page)
        attempt = self.start()
        self.submit(attempt, choice=self.right.id)
        pages = [reverse('home'), reverse('results'), reverse('quiz_detail', args=[self.quiz.id]),
                 reverse('quiz_result', args=[attempt.id]), reverse('leaderboard', args=[self.quiz.id])]
        for page in pages:
            self.assertEqual(self.client.get(page).status_code, 200, page)

    def test_signup_login_and_logout(self):
        response = self.client.post(reverse('signup'), {
            'username': 'ram', 'password1': 'Zx9!kkqpw', 'password2': 'Zx9!kkqpw'})
        self.assertRedirects(response, reverse('home'))
        self.assertContains(self.client.get(reverse('home')), 'Welcome back, ram')
        self.client.post(reverse('logout'))
        self.assertContains(self.client.get(reverse('home')), 'Get started')

        target = reverse('quiz_detail', args=[self.quiz.id])
        response = self.client.post(reverse('login'), {
            'username': 'sita', 'password': 'pass-for-tests', 'next': target})
        self.assertRedirects(response, target)

    def test_result_shows_the_score(self):
        attempt = self.start()
        self.submit(attempt, choice=self.right.id)
        self.assertContains(self.client.get(reverse('quiz_result', args=[attempt.id])), 'Your score: 1 out of 1')

    def test_answering_again_does_not_change_the_score(self):
        attempt = self.start()
        for choice in (self.wrong, self.right, self.right):
            self.submit(attempt, choice=choice.id)
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)
        self.assertEqual(Answer.objects.count(), 1)

    def test_bad_choice_is_ignored(self):
        attempt = self.start()
        for data in ({}, {'choice': 'abc'}, {'choice': 9999}):
            self.assertEqual(self.submit(attempt, **data).status_code, 302)
        self.assertEqual(Answer.objects.count(), 0)

    def test_text_question(self):
        self.question.question_type = 'TEXT'
        self.question.save()
        attempt = self.start()
        self.submit(attempt, answer='Kathmandu')
        self.assertEqual(Answer.objects.get().text_answer, 'Kathmandu')

    def test_inactive_quiz_is_hidden(self):
        self.quiz.is_active = False
        self.quiz.save()
        self.assertNotContains(self.client.get(reverse('quiz_list')), 'Capitals')
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('start_quiz', args=[self.quiz.id])).status_code, 404)

    def test_other_users_attempt_is_private(self):
        attempt = self.start()
        self.client.force_login(User.objects.create_user('hari'))
        self.assertEqual(self.client.get(reverse('quiz_result', args=[attempt.id])).status_code, 404)
