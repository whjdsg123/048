from celery import shared_task
from django.utils import timezone
from submissions.models import Submission
from problems.models import Problem
from .judger import judge_submission


@shared_task
def judge_submission_task(submission_id):
    try:
        submission = Submission.objects.select_related('problem', 'user').get(id=submission_id)
    except Submission.DoesNotExist:
        return {'error': 'Submission not found', 'submission_id': submission_id}
    
    problem = submission.problem
    user = submission.user
    
    had_accepted_before = Submission.objects.filter(
        user=user,
        problem=problem,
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
