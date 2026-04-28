from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Submission, SubmissionTestCase
from .forms import SubmissionForm
from problems.models import Problem
from judge.tasks import judge_submission_task


@login_required
def submit_code(request, problem_id):
    problem = get_object_or_404(Problem, pk=problem_id, is_public=True)
    
    if request.method == 'POST':
        form = SubmissionForm(request.POST, problem=problem)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.user = request.user
            submission.problem = problem
            submission.save()
            
            judge_submission_task.delay(submission.id)
            
            messages.success(request, '代码提交成功！正在评测中...')
            return redirect('submissions:submission_detail', pk=submission.id)
    else:
        form = SubmissionForm(problem=problem)
    
    recent_submissions = Submission.objects.filter(
        user=request.user, 
        problem=problem
    ).order_by('-submitted_at')[:5]
    
    context = {
        'form': form,
        'problem': problem,
        'recent_submissions': recent_submissions,
    }
    return render(request, 'submissions/submit_form.html', context)


def submission_list(request):
    submissions = Submission.objects.select_related('user', 'problem', 'contest').prefetch_related('test_case_results')
    
    username = request.GET.get('username')
    problem_id = request.GET.get('problem')
    status = request.GET.get('status')
    language = request.GET.get('language')
    
    if username:
        submissions = submissions.filter(user__username__icontains=username)
    
    if problem_id:
        submissions = submissions.filter(problem_id=problem_id)
    
    if status and status in [s[0] for s in Submission.STATUS_CHOICES]:
        submissions = submissions.filter(status=status)
    
    if language and language in [l[0] for l in Submission.LANGUAGE_CHOICES]:
        submissions = submissions.filter(language=language)
    
    paginator = Paginator(submissions, 20)
    page = request.GET.get('page')
    submissions = paginator.get_page(page)
    
    context = {
        'submissions': submissions,
        'username': username,
        'problem_id': problem_id,
        'status': status,
        'language': language,
    }
    return render(request, 'submissions/submission_list.html', context)


def submission_detail(request, pk):
    submission = get_object_or_404(
        Submission.objects.select_related('user', 'problem', 'contest'),
        pk=pk
    )
    test_case_results = submission.test_case_results.all()
    
    can_view_code = (
        request.user.is_authenticated and (
            request.user == submission.user or
            request.user.is_staff or
            request.user.is_superuser
        )
    )
    
    context = {
        'submission': submission,
        'test_case_results': test_case_results,
        'can_view_code': can_view_code,
    }
    return render(request, 'submissions/submission_detail.html', context)


@login_required
def my_submissions(request):
    submissions = Submission.objects.filter(
        user=request.user
    ).select_related('problem', 'contest').order_by('-submitted_at')
    
    paginator = Paginator(submissions, 20)
    page = request.GET.get('page')
    submissions = paginator.get_page(page)
    
    return render(request, 'submissions/my_submissions.html', {'submissions': submissions})


@login_required
def rejudge_submission(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, '您没有权限执行此操作')
        return redirect('submissions:submission_detail', pk=submission.id)
    
    submission.status = 'PD'
    submission.score = 0
    submission.execution_time = None
    submission.memory_used = None
    submission.error_message = None
    submission.judged_at = None
    submission.save()
    
    submission.test_case_results.all().delete()
    
    judge_submission_task.delay(submission.id)
    
    messages.success(request, '提交已重新加入评测队列')
    return redirect('submissions:submission_detail', pk=submission.id)
