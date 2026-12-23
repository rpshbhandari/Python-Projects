# CBE

An online exam site in Django. Users register and log in, keep a profile with a picture, and take timed exams built from a question bank of categorised multiple-choice questions.

## Run it

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Add questions and exams in the admin at `/admin/`.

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
