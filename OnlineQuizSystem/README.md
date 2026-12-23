# Online Quiz System

A quiz site in Django. Users sign up, pick a quiz, answer its questions one at a time, and see their result and the quiz's leaderboard.

## Run it

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Add quizzes, questions and choices in the admin at `/admin/`.

## Settings

The defaults are for your own machine only. Anywhere else, set these environment variables:

| Variable | Value |
| --- | --- |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | A long random string |
| `DJANGO_ALLOWED_HOSTS` | The site's host names, separated by commas |

## Test

```bash
python manage.py test
```
