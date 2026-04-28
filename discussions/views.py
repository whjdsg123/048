from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from .models import (
    Discussion, DiscussionReply, Solution, SolutionComment,
    DiscussionLike, SolutionLike
)
from .forms import (
    DiscussionForm, DiscussionReplyForm, SolutionForm, SolutionCommentForm
)
from problems.models import Problem


def discussion_list(request):
    discussions = Discussion.objects.select_related('author', 'problem').prefetch_related('tags')
    
    tag = request.GET.get('tag')
    problem_id = request.GET.get('problem')
    search = request.GET.get('search')
    
    if tag:
        discussions = discussions.filter(tags__name__in=[tag])
    
    if problem_id:
        discussions = discussions.filter(problem_id=problem_id)
    
    if search:
        discussions = discussions.filter(
            Q(title__icontains=search) | Q(content__icontains=search)
        )
    
    paginator = Paginator(discussions, 20)
    page = request.GET.get('page')
    discussions = paginator.get_page(page)
    
    problems_with_discussions = Problem.objects.filter(
        is_public=True,
        discussions__isnull=False
    ).annotate(
        discussion_count=Count('discussions')
    ).order_by('-discussion_count')[:10]
    
    context = {
        'discussions': discussions,
        'tag': tag,
        'problem_id': problem_id,
        'search': search,
        'problems_with_discussions': problems_with_discussions,
    }
    return render(request, 'discussions/discussion_list.html', context)


def discussion_detail(request, pk):
    discussion = get_object_or_404(
        Discussion.objects.select_related('author', 'problem'),
        pk=pk
    )
    
    discussion.increment_view_count()
    
    replies = DiscussionReply.objects.filter(
        discussion=discussion,
        parent__isnull=True
    ).select_related('author').prefetch_related('children').order_by('created_at')
    
    is_liked = False
    if request.user.is_authenticated:
        is_liked = DiscussionLike.objects.filter(
            discussion=discussion,
            user=request.user
        ).exists()
    
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, '请先登录')
            return redirect('users:login')
        
        form = DiscussionReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.discussion = discussion
            reply.author = request.user
            
            parent_id = request.POST.get('parent_id')
            if parent_id:
                parent = get_object_or_404(DiscussionReply, pk=parent_id)
                reply.parent = parent
            
            reply.save()
            discussion.reply_count += 1
            discussion.save()
            
            messages.success(request, '回复成功！')
            return redirect('discussions:discussion_detail', pk=pk)
    else:
        form = DiscussionReplyForm()
    
    context = {
        'discussion': discussion,
        'replies': replies,
        'form': form,
        'is_liked': is_liked,
    }
    return render(request, 'discussions/discussion_detail.html', context)


@login_required
def discussion_create(request):
    if request.method == 'POST':
        form = DiscussionForm(request.POST)
        if form.is_valid():
            discussion = form.save(commit=False)
            discussion.author = request.user
            discussion.save()
            form.save_m2m()
            messages.success(request, '讨论创建成功！')
            return redirect('discussions:discussion_detail', pk=discussion.id)
    else:
        form = DiscussionForm()
    
    return render(request, 'discussions/discussion_form.html', {'form': form, 'title': '创建讨论'})


@login_required
def discussion_edit(request, pk):
    discussion = get_object_or_404(Discussion, pk=pk)
    
    if request.user != discussion.author and not request.user.is_staff:
        messages.error(request, '您没有权限编辑此讨论')
        return redirect('discussions:discussion_detail', pk=pk)
    
    if request.method == 'POST':
        form = DiscussionForm(request.POST, instance=discussion)
        if form.is_valid():
            form.save()
            messages.success(request, '讨论更新成功！')
            return redirect('discussions:discussion_detail', pk=pk)
    else:
        form = DiscussionForm(instance=discussion)
    
    return render(request, 'discussions/discussion_form.html', {'form': form, 'title': '编辑讨论', 'discussion': discussion})


@login_required
def discussion_like(request, pk):
    discussion = get_object_or_404(Discussion, pk=pk)
    
    like, created = DiscussionLike.objects.get_or_create(
        discussion=discussion,
        user=request.user
    )
    
    if created:
        discussion.like_count += 1
        discussion.save()
        messages.success(request, '点赞成功！')
    else:
        like.delete()
        discussion.like_count -= 1
        discussion.save()
        messages.success(request, '已取消点赞')
    
    return redirect('discussions:discussion_detail', pk=pk)


def solution_list(request):
    solutions = Solution.objects.filter(
        is_approved=True
    ).select_related('author', 'problem').prefetch_related('tags')
    
    tag = request.GET.get('tag')
    problem_id = request.GET.get('problem')
    language = request.GET.get('language')
    search = request.GET.get('search')
    
    if tag:
        solutions = solutions.filter(tags__name__in=[tag])
    
    if problem_id:
        solutions = solutions.filter(problem_id=problem_id)
    
    if language:
        solutions = solutions.filter(language=language)
    
    if search:
        solutions = solutions.filter(
            Q(title__icontains=search) | Q(content__icontains=search)
        )
    
    paginator = Paginator(solutions, 20)
    page = request.GET.get('page')
    solutions = paginator.get_page(page)
    
    languages = Solution.objects.values_list('language', flat=True).distinct()
    
    context = {
        'solutions': solutions,
        'tag': tag,
        'problem_id': problem_id,
        'language': language,
        'search': search,
        'languages': languages,
    }
    return render(request, 'discussions/solution_list.html', context)


def solution_detail(request, pk):
    solution = get_object_or_404(
        Solution.objects.select_related('author', 'problem'),
        pk=pk,
        is_approved=True
    )
    
    solution.increment_view_count()
    
    comments = SolutionComment.objects.filter(
        solution=solution,
        parent__isnull=True
    ).select_related('author').prefetch_related('children').order_by('created_at')
    
    is_liked = False
    if request.user.is_authenticated:
        is_liked = SolutionLike.objects.filter(
            solution=solution,
            user=request.user
        ).exists()
    
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, '请先登录')
            return redirect('users:login')
        
        form = SolutionCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.solution = solution
            comment.author = request.user
            
            parent_id = request.POST.get('parent_id')
            if parent_id:
                parent = get_object_or_404(SolutionComment, pk=parent_id)
                comment.parent = parent
            
            comment.save()
            solution.comment_count += 1
            solution.save()
            
            messages.success(request, '评论成功！')
            return redirect('discussions:solution_detail', pk=pk)
    else:
        form = SolutionCommentForm()
    
    context = {
        'solution': solution,
        'comments': comments,
        'form': form,
        'is_liked': is_liked,
    }
    return render(request, 'discussions/solution_detail.html', context)


@login_required
def solution_create(request):
    if request.method == 'POST':
        form = SolutionForm(request.POST)
        if form.is_valid():
            solution = form.save(commit=False)
            solution.author = request.user
            solution.save()
            form.save_m2m()
            messages.success(request, '题解创建成功！')
            return redirect('discussions:solution_detail', pk=solution.id)
    else:
        form = SolutionForm()
    
    return render(request, 'discussions/solution_form.html', {'form': form, 'title': '创建题解'})


@login_required
def solution_edit(request, pk):
    solution = get_object_or_404(Solution, pk=pk)
    
    if request.user != solution.author and not request.user.is_staff:
        messages.error(request, '您没有权限编辑此题解')
        return redirect('discussions:solution_detail', pk=pk)
    
    if request.method == 'POST':
        form = SolutionForm(request.POST, instance=solution)
        if form.is_valid():
            form.save()
            messages.success(request, '题解更新成功！')
            return redirect('discussions:solution_detail', pk=pk)
    else:
        form = SolutionForm(instance=solution)
    
    return render(request, 'discussions/solution_form.html', {'form': form, 'title': '编辑题解', 'solution': solution})


@login_required
def solution_like(request, pk):
    solution = get_object_or_404(Solution, pk=pk)
    
    like, created = SolutionLike.objects.get_or_create(
        solution=solution,
        user=request.user
    )
    
    if created:
        solution.like_count += 1
        solution.save()
        messages.success(request, '点赞成功！')
    else:
        like.delete()
        solution.like_count -= 1
        solution.save()
        messages.success(request, '已取消点赞')
    
    return redirect('discussions:solution_detail', pk=pk)
