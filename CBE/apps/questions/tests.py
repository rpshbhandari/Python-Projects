from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Question


class QuestionTests(TestCase):
    def test_the_question_bank_needs_a_login(self):
        question = Question.objects.create(text='2+2?', question_type='MCQ')
        pages = [reverse('questions:question_list'), reverse('questions:question_detail', args=[question.pk])]
        for page in pages:
            self.assertEqual(self.client.get(page).status_code, 302)
        self.client.force_login(User.objects.create_user('ram'))
        for page in pages:
            self.assertContains(self.client.get(page), '2+2?')
