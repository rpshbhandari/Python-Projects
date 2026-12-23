from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', LoginView.as_view(template_name='login.html', redirect_authenticated_user=True), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('signup/', views.signup, name='signup'),
    path('quiz/', views.quiz_list, name='quiz'),
    path('quiz/list/', views.quiz_list, name='quiz_list'),
    path('quiz/<int:quiz_id>/', views.quiz_detail, name='quiz_detail'),
    path('quiz/<int:quiz_id>/start/', views.start_quiz, name='start_quiz'),
    path('attempt/<int:attempt_id>/question/', views.quiz_question, name='quiz_question'),
    path('attempt/<int:attempt_id>/question/<int:question_id>/submit/', views.submit_answer, name='submit_answer'),
    path('attempt/<int:attempt_id>/result/', views.quiz_result, name='quiz_result'),
    path('results/', views.results, name='results'),
    path('quiz/<int:quiz_id>/leaderboard/', views.leaderboard, name='leaderboard'),
]
