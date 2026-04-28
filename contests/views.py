from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from .models import (
    Contest, ContestParticipation, ContestProblem, 
    ContestSubmission, ContestRanking
)
from .forms import ContestForm, ContestPasswordForm
from problems.models import Problem
from submissions.models import Submission
from judge.tasks import judge_submission_task


def is_staff_or_superuser(user):
    return user.is_staff or user.is_superuser


def contest_list(request):
    contests = Contest.objects.filter(is_public=True).select_related('created_by')
    
    status = request.GET.get('status')
    now = timezone.now()
    
    if status == 'upcoming':
        contests = contests.filter(start_time__gt=now)
    elif status == 'running':
        contests = contests.filter(start_time__lte=now, end_time__gte=now)
    elif status == 'ended':
        contests = contests.filter(end_time__lt=now)
    
    paginator = Paginator(contests, 10)
    page = request.GET.get('page')
    contests = paginator.get_page(page)
    
    context = {
        'contests': contests,
        'status': status,
        'now': now,
    }
    return render(request, 'contests/contest_list.html', context)


def contest_detail(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    now = timezone.now()
    is_running = contest.start_time <= now <= contest.end_time
    is_ended = now > contest.end_time
    is_upcoming = now < contest.start_time
    
    is_registered = False
    if request.user.is_authenticated:
        is_registered = contest.is_user_registered(request.user)
    
    can_view_problems = (
        is_registered and (is_running or is_ended)
    ) or request.user.is_staff or request.user.is_superuser
    
    contest_problems = []
    if can_view_problems:
        contest_problems = ContestProblem.objects.filter(
            contest=contest
        ).select_related('problem').order_by('problem_order')
        
        if request.user.is_authenticated and is_registered:
            participation = ContestParticipation.objects.filter(
                contest=contest,
                user=request.user
            ).first()
            
            if participation:
                contest_submissions = ContestSubmission.objects.filter(
                    participation=participation
                ).select_related('submission', 'problem')
                
                for cp in contest_problems:
                    cp.user_status = 'unsolved'
                    cp.attempts = 0
                    for cs in contest_submissions:
                        if cs.problem == cp:
                            cp.attempts += 1
                            if cs.submission.status == 'AC':
                                cp.user_status = 'solved'
                                break
    
    context = {
        'contest': contest,
        'is_running': is_running,
        'is_ended': is_ended,
        'is_upcoming': is_upcoming,
        'is_registered': is_registered,
        'can_view_problems': can_view_problems,
        'contest_problems': contest_problems,
    }
    return render(request, 'contests/contest_detail.html', context)


@login_required
def contest_register(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    now = timezone.now()
    
    if now > contest.end_time:
        messages.error(request, '比赛已结束，无法注册')
        return redirect('contests:contest_detail', pk=pk)
    
    if contest.is_user_registered(request.user):
        messages.info(request, '您已经注册过该比赛')
        return redirect('contests:contest_detail', pk=pk)
    
    if contest.password:
        if request.method == 'POST':
            form = ContestPasswordForm(request.POST)
            if form.is_valid():
                if form.cleaned_data['password'] == contest.password:
                    ContestParticipation.objects.create(
                        contest=contest,
                        user=request.user
                    )
                    messages.success(request, '注册成功！')
                    return redirect('contests:contest_detail', pk=pk)
                else:
                    messages.error(request, '密码错误')
        else:
            form = ContestPasswordForm()
        
        return render(request, 'contests/contest_register.html', {
            'form': form,
            'contest': contest
        })
    else:
        ContestParticipation.objects.create(
            contest=contest,
            user=request.user
        )
        messages.success(request, '注册成功！')
        return redirect('contests:contest_detail', pk=pk)


@login_required
def contest_problem_detail(request, contest_pk, problem_order):
    contest = get_object_or_404(Contest, pk=contest_pk)
    contest_problem = get_object_or_404(
        ContestProblem.objects.select_related('problem'),
        contest=contest,
        problem_order=problem_order
    )
    problem = contest_problem.problem
    now = timezone.now()
    
    if not request.user.is_staff and not request.user.is_superuser:
        if not contest.is_user_registered(request.user):
            messages.error(request, '请先注册比赛')
            return redirect('contests:contest_register', pk=contest.pk)
        if now < contest.start_time or now > contest.end_time:
            messages.error(request, '比赛不在进行中')
            return redirect('contests:contest_detail', pk=contest.pk)
    
    sample_cases = problem.test_cases.filter(is_sample=True)
    
    context = {
        'contest': contest,
        'contest_problem': contest_problem,
        'problem': problem,
        'sample_cases': sample_cases,
    }
    return render(request, 'contests/contest_problem_detail.html', context)


@login_required
def contest_submit(request, contest_pk, problem_order):
    contest = get_object_or_404(Contest, pk=contest_pk)
    contest_problem = get_object_or_404(
        ContestProblem.objects.select_related('problem'),
        contest=contest,
        problem_order=problem_order
    )
    problem = contest_problem.problem
    now = timezone.now()
    
    if not request.user.is_staff and not request.user.is_superuser:
        if not contest.is_user_registered(request.user):
            messages.error(request, '请先注册比赛')
            return redirect('contests:contest_register', pk=contest.pk)
        if now < contest.start_time or now > contest.end_time:
            messages.error(request, '比赛不在进行中')
            return redirect('contests:contest_detail', pk=contest.pk)
    
    if request.method == 'POST':
        from submissions.forms import SubmissionForm
        form = SubmissionForm(request.POST, problem=problem)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.user = request.user
            submission.problem = problem
            submission.contest = contest
            submission.save()
            
            participation = ContestParticipation.objects.get(
                contest=contest,
                user=request.user
            )
            
            ContestSubmission.objects.create(
                contest=contest,
                participation=participation,
                problem=contest_problem,
                submission=submission
            )
            
            judge_submission_task.delay(submission.id)
            
            messages.success(request, '代码提交成功！正在评测中...')
            return redirect('contests:contest_my_submissions', pk=contest.pk)
    else:
        from submissions.forms import SubmissionForm
        form = SubmissionForm(problem=problem)
    
    context = {
        'form': form,
        'contest': contest,
        'contest_problem': contest_problem,
        'problem': problem,
    }
    return render(request, 'contests/contest_submit.html', context)


@login_required
def contest_my_submissions(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    
    if not contest.is_user_registered(request.user):
        messages.error(request, '请先注册比赛')
        return redirect('contests:contest_register', pk=contest.pk)
    
    participation = ContestParticipation.objects.filter(
        contest=contest,
        user=request.user
    ).first()
    
    submissions = []
    if participation:
        contest_submissions = ContestSubmission.objects.filter(
            participation=participation
        ).select_related('submission', 'problem', 'submission__problem').order_by('-submitted_at')
        
        submissions = [
            {
                'contest_submission': cs,
                'submission': cs.submission,
                'problem': cs.problem,
            }
            for cs in contest_submissions
        ]
    
    context = {
        'contest': contest,
        'submissions': submissions,
    }
    return render(request, 'contests/contest_my_submissions.html', context)


def contest_rankings(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    now = timezone.now()
    
    if not request.user.is_staff and not request.user.is_superuser:
        if now < contest.end_time:
            messages.error(request, '比赛未结束，暂时无法查看排名')
            return redirect('contests:contest_detail', pk=contest.pk)
    
    rankings = ContestRanking.objects.filter(
        contest=contest
    ).select_related('participation', 'participation__user').order_by('rank')
    
    paginator = Paginator(rankings, 50)
    page = request.GET.get('page')
    rankings = paginator.get_page(page)
    
    context = {
        'contest': contest,
        'rankings': rankings,
    }
    return render(request, 'contests/contest_rankings.html', context)


@login_required
@user_passes_test(is_staff_or_superuser)
def contest_create(request):
    if request.method == 'POST':
        form = ContestForm(request.POST)
        if form.is_valid():
            contest = form.save(commit=False)
            contest.created_by = request.user
            contest.save()
            messages.success(request, '比赛创建成功！')
            return redirect('contests:contest_detail', pk=contest.id)
    else:
        form = ContestForm()
    
    return render(request, 'contests/contest_form.html', {'form': form, 'title': '创建比赛'})


@login_required
@user_passes_test(is_staff_or_superuser)
def contest_edit(request, pk):
    contest = get_object_or_404(Contest, pk=pk)
    
    if request.method == 'POST':
        form = ContestForm(request.POST, instance=contest)
        if form.is_valid():
            form.save()
            messages.success(request, '比赛更新成功！')
            return redirect('contests:contest_detail', pk=contest.id)
    else:
        form = ContestForm(instance=contest)
    
    return render(request, 'contests/contest_form.html', {'form': form, 'title': '编辑比赛', 'contest': contest})
