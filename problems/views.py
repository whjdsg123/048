from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from .models import Problem, TestCase
from .forms import ProblemForm, TestCaseForm
from submissions.models import Submission


def is_staff_or_superuser(user):
    return user.is_staff or user.is_superuser


def problem_list(request):
    problems = Problem.objects.filter(is_public=True).select_related('author').prefetch_related('tags')
    
    difficulty = request.GET.get('difficulty')
    tag = request.GET.get('tag')
    search = request.GET.get('search')
    
    if difficulty and difficulty in ['easy', 'medium', 'hard']:
        problems = problems.filter(difficulty=difficulty)
    
    if tag:
        problems = problems.filter(tags__name__in=[tag])
    
    if search:
        problems = problems.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )
    
    paginator = Paginator(problems, 20)
    page = request.GET.get('page')
    problems = paginator.get_page(page)
    
    user_solved = set()
    if request.user.is_authenticated:
        user_solved = set(
            Submission.objects.filter(
                user=request.user, 
                status='AC', 
                problem__is_public=True
            ).values_list('problem_id', flat=True).distinct()
        )
    
    context = {
        'problems': problems,
        'user_solved': user_solved,
        'difficulty': difficulty,
        'tag': tag,
        'search': search,
    }
    return render(request, 'problems/problem_list.html', context)


def problem_detail(request, pk):
    problem = get_object_or_404(Problem, pk=pk, is_public=True)
    test_cases = problem.test_cases.all()
    sample_cases = test_cases.filter(is_sample=True)
    
    user_submissions = []
    if request.user.is_authenticated:
        user_submissions = Submission.objects.filter(
            user=request.user, 
            problem=problem
        ).order_by('-submitted_at')[:10]
    
    context = {
        'problem': problem,
        'sample_cases': sample_cases,
        'test_cases_count': test_cases.count(),
        'user_submissions': user_submissions,
    }
    return render(request, 'problems/problem_detail.html', context)


@login_required
@user_passes_test(is_staff_or_superuser)
def problem_create(request):
    if request.method == 'POST':
        form = ProblemForm(request.POST)
        if form.is_valid():
            problem = form.save(commit=False)
            problem.author = request.user
            problem.save()
            form.save_m2m()
            messages.success(request, '题目创建成功！请添加测试用例。')
            return redirect('problems:testcase_create', problem_id=problem.id)
    else:
        form = ProblemForm()
    
    return render(request, 'problems/problem_form.html', {'form': form, 'title': '创建题目'})


@login_required
@user_passes_test(is_staff_or_superuser)
def problem_update(request, pk):
    problem = get_object_or_404(Problem, pk=pk)
    
    if request.method == 'POST':
        form = ProblemForm(request.POST, instance=problem)
        if form.is_valid():
            form.save()
            messages.success(request, '题目更新成功！')
            return redirect('problems:problem_detail', pk=problem.id)
    else:
        form = ProblemForm(instance=problem)
    
    return render(request, 'problems/problem_form.html', {'form': form, 'title': '编辑题目', 'problem': problem})


@login_required
@user_passes_test(is_staff_or_superuser)
def problem_delete(request, pk):
    problem = get_object_or_404(Problem, pk=pk)
    
    if request.method == 'POST':
        problem.delete()
        messages.success(request, '题目删除成功！')
        return redirect('problems:problem_list')
    
    return render(request, 'problems/problem_confirm_delete.html', {'problem': problem})


@login_required
@user_passes_test(is_staff_or_superuser)
def testcase_create(request, problem_id):
    problem = get_object_or_404(Problem, pk=problem_id)
    
    if request.method == 'POST':
        form = TestCaseForm(request.POST)
        if form.is_valid():
            test_case = form.save(commit=False)
            test_case.problem = problem
            test_case.save()
            messages.success(request, '测试用例添加成功！')
            return redirect('problems:testcase_create', problem_id=problem.id)
    else:
        form = TestCaseForm()
    
    test_cases = problem.test_cases.all()
    context = {
        'form': form,
        'problem': problem,
        'test_cases': test_cases,
        'title': '添加测试用例',
    }
    return render(request, 'problems/testcase_form.html', context)


@login_required
@user_passes_test(is_staff_or_superuser)
def testcase_delete(request, pk):
    test_case = get_object_or_404(TestCase, pk=pk)
    problem_id = test_case.problem.id
    
    if request.method == 'POST':
        test_case.delete()
        messages.success(request, '测试用例删除成功！')
    
    return redirect('problems:testcase_create', problem_id=problem_id)
