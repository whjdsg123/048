from celery import shared_task
from django.utils import timezone
from django.db import transaction
from submissions.models import Submission
from problems.models import Problem
from contests.models import (
    Contest, ContestParticipation, ContestSubmission, 
    ContestProblem, ContestRanking
)
from .judger import judge_submission
from .plagiarism import check_plagiarism_for_submission


@shared_task
def judge_submission_task(submission_id):
    try:
        submission = Submission.objects.select_related('problem', 'user', 'contest').get(id=submission_id)
    except Submission.DoesNotExist:
        return {'error': 'Submission not found', 'submission_id': submission_id}
    
    problem = submission.problem
    user = submission.user
    
    had_accepted_before = Submission.objects.filter(
        user=user,
        problem=problem,
        status='AC'
    ).exists()
    
    contest_had_accepted_before = False
    if submission.contest:
        contest_had_accepted_before = Submission.objects.filter(
            user=user,
            problem=problem,
            contest=submission.contest,
            status='AC'
        ).exists()
    
    try:
        result = judge_submission(submission)
        
        submission.status = result['status']
        submission.score = result['score']
        submission.execution_time = result['execution_time']
        submission.memory_used = result['memory_used']
        submission.error_message = result['error_message']
        submission.judged_at = timezone.now()
        submission.save()
        
        problem.total_submissions += 1
        if result['status'] == 'AC':
            problem.total_accepted += 1
        problem.save()
        
        user.total_submissions += 1
        if result['status'] == 'AC' and not had_accepted_before:
            user.solved_problems += 1
        user.save()
        
        if submission.contest:
            update_contest_ranking.delay(submission.id, result['status'])
        
        if result['status'] == 'AC':
            check_plagiarism_task.delay(submission.id)
        
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    f"contest_{submission.contest_id if submission.contest else 'global'}",
                    {
                        'type': 'submission_judged',
                        'submission_id': submission.id,
                        'status': result['status'],
                        'user_id': user.id,
                    }
                )
        except Exception:
            pass
        
        return {
            'submission_id': submission_id,
            'status': result['status'],
            'score': result['score'],
            'success': True
        }
        
    except Exception as e:
        submission.status = 'IE'
        submission.error_message = str(e)
        submission.judged_at = timezone.now()
        submission.save()
        
        problem.total_submissions += 1
        problem.save()
        
        return {
            'submission_id': submission_id,
            'status': 'IE',
            'error': str(e),
            'success': False
        }


@shared_task
def update_contest_ranking(submission_id, status):
    try:
        submission = Submission.objects.select_related(
            'user', 'problem', 'contest'
        ).get(id=submission_id)
    except Submission.DoesNotExist:
        return {'error': 'Submission not found'}
    
    if not submission.contest:
        return {'error': 'Not a contest submission'}
    
    contest = submission.contest
    user = submission.user
    
    try:
        participation = ContestParticipation.objects.get(contest=contest, user=user)
    except ContestParticipation.DoesNotExist:
        return {'error': 'User not registered for contest'}
    
    try:
        contest_problem = ContestProblem.objects.get(contest=contest, problem=submission.problem)
    except ContestProblem.DoesNotExist:
        return {'error': 'Problem not in contest'}
    
    try:
        contest_submission = ContestSubmission.objects.get(submission=submission)
    except ContestSubmission.DoesNotExist:
        return {'error': 'ContestSubmission not found'}
    
    with transaction.atomic():
        had_accepted = Submission.objects.filter(
            user=user,
            problem=submission.problem,
            contest=contest,
            status='AC'
        ).exclude(id=submission_id).exists()
        
        if status == 'AC' and not had_accepted:
            contest_submission.is_first_accepted = True
            
            time_diff = submission.submitted_at - contest.start_time
            minutes = int(time_diff.total_seconds() // 60)
            penalty = minutes + (contest_submission.wrong_attempts * 20)
            contest_submission.penalty = penalty
            contest_submission.save()
            
            participation.total_score += contest_problem.points
            participation.total_penalty += penalty
            participation.last_submission_time = submission.submitted_at
            participation.save()
        elif status in ['WA', 'TLE', 'MLE', 'RE'] and not had_accepted:
            contest_submission.wrong_attempts += 1
            contest_submission.save()
        
        recalculate_contest_rankings(contest.id)
    
    try:
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                f"contest_{contest.id}",
                {
                    'type': 'ranking_updated',
                    'contest_id': contest.id,
                }
            )
    except Exception:
        pass
    
    return {'success': True}


def recalculate_contest_rankings(contest_id):
    try:
        contest = Contest.objects.get(id=contest_id)
    except Contest.DoesNotExist:
        return
    
    participations = ContestParticipation.objects.filter(
        contest=contest
    ).order_by('-total_score', 'total_penalty', 'last_submission_time')
    
    contest_problems = list(ContestProblem.objects.filter(
        contest=contest
    ).order_by('problem_order'))
    
    problem_map = {cp.problem_id: cp for cp in contest_problems}
    
    for rank, participation in enumerate(participations, 1):
        participation.rank = rank
        participation.save(update_fields=['rank'])
        
        problem_statuses = {}
        contest_submissions = ContestSubmission.objects.filter(
            participation=participation
        ).select_related('problem', 'submission')
        
        for cs in contest_submissions:
            problem_id = cs.problem.problem_id
            if problem_id not in problem_statuses:
                problem_statuses[problem_id] = {
                    'status': 'unsolved',
                    'attempts': 0,
                    'penalty': 0,
                    'solved_at': None,
                }
            
            status = problem_statuses[problem_id]
            status['attempts'] = cs.wrong_attempts
            
            if cs.is_first_accepted:
                status['status'] = 'solved'
                status['penalty'] = cs.penalty
                status['solved_at'] = cs.submitted_at.isoformat() if cs.submitted_at else None
            elif cs.submission.status in ['WA', 'TLE', 'MLE', 'RE']:
                if status['status'] != 'solved':
                    status['status'] = 'attempted'
        
        solved_count = sum(1 for s in problem_statuses.values() if s['status'] == 'solved')
        
        ContestRanking.objects.update_or_create(
            contest=contest,
            participation=participation,
            defaults={
                'rank': rank,
                'total_score': participation.total_score,
                'total_penalty': participation.total_penalty,
                'solved_problems': solved_count,
                'problem_statuses': problem_statuses,
            }
        )


@shared_task
def check_plagiarism_task(submission_id):
    from django.conf import settings
    threshold = getattr(settings, 'PLAGIARISM_THRESHOLD', 0.7)
    
    try:
        submission = Submission.objects.select_related('user', 'problem').get(id=submission_id)
    except Submission.DoesNotExist:
        return {'error': 'Submission not found'}
    
    if submission.status != 'AC':
        return {'error': 'Submission not accepted'}
    
    results = check_plagiarism_for_submission(submission, threshold)
    
    return {
        'submission_id': submission_id,
        'plagiarism_count': len(results),
        'results': results
    }
