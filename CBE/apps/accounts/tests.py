from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountTests(TestCase):
    def test_register_then_login(self):
        response = self.client.post(reverse('accounts:register'), {
            'username': 'ram', 'password1': 'Zx9!kkqpw', 'password2': 'Zx9!kkqpw'})
        self.assertRedirects(response, reverse('accounts:login'))
        response = self.client.post(reverse('accounts:login'), {
            'username': 'ram', 'password': 'Zx9!kkqpw', 'next': reverse('exams:exam_list')})
        self.assertRedirects(response, reverse('exams:exam_list'))

    def test_login_ignores_other_sites(self):
        User.objects.create_user('ram', password='pass-for-tests')
        response = self.client.post(reverse('accounts:login'), {
            'username': 'ram', 'password': 'pass-for-tests', 'next': 'https://example.com/'})
        self.assertRedirects(response, reverse('home:home'))

    def test_logout_needs_a_post(self):
        self.client.force_login(User.objects.create_user('ram'))
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('accounts:logout')), reverse('core:index'))
