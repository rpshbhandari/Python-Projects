from django.contrib.auth import logout, views as auth_views
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.shortcuts import redirect
from django.views.generic import FormView, View
from django.urls import reverse_lazy

# Login View
class LoginView(auth_views.LoginView):
    """Django's login view, which also sends the user on to the page in 'next'."""
    template_name = 'accounts/login.html'
    next_page = reverse_lazy('home:home')

    def form_valid(self, form):
        messages.success(self.request, f'Welcome {form.get_user().username}!')
        return super().form_valid(form)

# Registration View
class RegisterView(FormView):
    template_name = 'accounts/register.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        form.save()
        username = form.cleaned_data.get('username')
        messages.success(self.request, f'Account created for {username}!')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        return super().form_invalid(form)

# Logout View
class LogoutView(View):
    """POST only, so that a link on another site cannot log the user out."""

    def post(self, request):
        logout(request)
        messages.info(request, 'You have been logged out.')
        return redirect('core:index')
