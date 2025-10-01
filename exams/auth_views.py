from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from .forms import UserRegistrationForm, UserProfileForm
from .models import UserProfile


class CustomLoginView(LoginView):
    """Custom login view with redirect to dashboard"""
    template_name = 'auth/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('dashboard')


def register(request):
    """User registration view"""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful! Welcome to the Exam Simulator.')
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'auth/register.html', {'form': form})


@login_required
def dashboard(request):
    """User dashboard based on role"""
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            'role': 'STUDENT',
            'grade': 'GRADE_12'
        }
    )
    
    context = {
        'profile': profile,
        'user': request.user,
    }
    
    if profile.role == 'STUDENT':
        return render(request, 'dashboard/student_dashboard.html', context)
    elif profile.role == 'TEACHER':
        return render(request, 'dashboard/teacher_dashboard.html', context)
    else:
        return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def profile(request):
    """User profile view and edit"""
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            'role': 'STUDENT',
            'grade': 'GRADE_12'
        }
    )
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
    
    return render(request, 'auth/profile.html', {'form': form})


def logout_view(request):
    """Custom logout view"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('home')
