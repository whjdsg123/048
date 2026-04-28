from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from .forms import UserRegistrationForm, UserProfileForm
from .models import User, UserStatistics
from problems.models import Problem
from submissions.models import Submission


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserStatistics.objects.create(user=user)
            login(request, user)
            messages.success(request, f'注册成功！欢迎 {user.username}')
            return redirect('problems:problem_list')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'users/register.html', {'form': form})


def user_login(request):
    if request.user.is_authenticated:
        return redirect('problems:problem_list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'欢迎回来，{user.username}')
            next_url = request.GET.get('next')
            return redirect(next_url or 'problems:problem_list')
        else:
            messages.error(request, '用户名或密码错误')
    
    return render(request, 'users/login.html')


@login_required
def user_logout(request):
    logout(request)
    messages.info(request, '已成功退出登录')
    return redirect('users:login')


@login_required
def profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '个人信息更新成功')
            return redirect('users:profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    recent_submissions = Submission.objects.filter(user=request.user).select_related('problem')[:10]
    solved_problems = Submission.objects.filter(
        user=request.user, 
        status='AC'
    ).values('problem').distinct().count()
    
    context = {
        'form': form,
        'recent_submissions': recent_submissions,
        'solved_problems': solved_problems,
    }
    return render(request, 'users/profile.html', context)


def user_detail(request, username):
    user = get_object_or_404(User, username=username)
    
    solved_problems = Submission.objects.filter(
        user=user, 
        status='AC'
    ).values('problem').distinct().count()
    
    submissions = Submission.objects.filter(user=user).select_related('problem').order_by('-submitted_at')[:20]
    
    submission_stats = Submission.objects.filter(user=user).values('status').annotate(
        count=Count('id')
    ).order_by('-count')
    
    context = {
        'profile_user': user,
        'solved_problems': solved_problems,
        'submissions': submissions,
        'submission_stats': submission_stats,
    }
    return render(request, 'users/user_detail.html', context)


def rankings(request):
    users = User.objects.filter(is_active=True).order_by('-rating', 'solved_problems')
    return render(request, 'users/rankings.html', {'users': users})
