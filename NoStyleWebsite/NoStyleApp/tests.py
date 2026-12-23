from django.test import TestCase
from django.urls import reverse

from .models import Post


class PostTests(TestCase):
    def setUp(self):
        self.post = Post.objects.create(title='First post', content='Hello <b>reader</b>')

    def test_home_lists_posts(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, '<title>Home - My Blog</title>', html=True)
        self.assertContains(response, reverse('detail', args=[self.post.id]))

    def test_detail_shows_the_post(self):
        response = self.client.get(reverse('detail', args=[self.post.id]))
        self.assertContains(response, '<title>First post</title>', html=True)
        self.assertContains(response, 'Hello &lt;b&gt;reader&lt;/b&gt;')

    def test_unknown_post_is_404(self):
        self.assertEqual(self.client.get(reverse('detail', args=[999])).status_code, 404)
