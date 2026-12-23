from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Profile


class ProfileTests(TestCase):
    def test_login_is_required(self):
        for name in ('home', 'profile', 'edit_profile'):
            self.assertEqual(self.client.get(reverse(f'home:{name}')).status_code, 302)

    def test_a_new_user_can_open_and_edit_the_profile(self):
        self.client.force_login(User.objects.create_user('ram'))
        for name in ('home', 'profile', 'edit_profile'):
            self.assertEqual(self.client.get(reverse(f'home:{name}')).status_code, 200)
        self.assertRedirects(self.client.post(reverse('home:edit_profile'), {'bio': 'Hello'}), reverse('home:profile'))
        self.assertEqual(Profile.objects.get().bio, 'Hello')
