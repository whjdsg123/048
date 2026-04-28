from django.db import models
from django.utils import timezone


STATUS_CHOICES = [
    ('PD', 'Pending'),
    ('CE', 'Compile Error'),
    ('AC', 'Accepted'),
    ('WA', 'Wrong Answer'),
    ('TLE', 'Time Limit Exceeded'),
    ('MLE', 'Memory Limit Exceeded'),
    ('RE', 'Runtime Error'),
    ('OLE', 'Output Limit Exceeded'),
    ('PE', 'Presentation Error'),
    ('IE', 'Internal Error'),
]

LANGUAGE_CHOICES = [
    ('cpp', 'C++'),
    ('c', 'C'),
    ('java', 'Java'),
    ('python', 'Python'),
]


class Submission(models.Model):
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='submissions', verbose_name='用户')
    problem = models.ForeignKey('problems.Problem', on_delete=models.CASCADE, related_name='submissions', verbose_name='题目')
    contest = models.ForeignKey('contests.Contest', on_delete=models.SET_NULL, null=True, blank=True, related_name='submissions', verbose_name='比赛')
    code = models.TextField(verbose_name='提交代码')
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, verbose_name='编程语言')
    status = models.CharField(max_length=3, choices=STATUS_CHOICES, default='PD', verbose_name='评测状态')
    score = models.IntegerField(default=0, verbose_name='得分')
    execution_time = models.IntegerField(null=True, blank=True, verbose_name='执行时间(ms)')
    memory_used = models.IntegerField(null=True, blank=True, verbose_name='使用内存(KB)')
    error_message = models.TextField(blank=True, null=True, verbose_name='错误信息')
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')
    judged_at = models.DateTimeField(null=True, blank=True, verbose_name='评测时间')

    class Meta:
        db_table = 'submissions'
        verbose_name = '提交记录'
        verbose_name_plural = '提交记录列表'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['user', 'problem']),
            models.Index(fields=['status']),
            models.Index(fields=['submitted_at']),
        ]

    def __str__(self):
        return f"提交 #{self.id} - {self.user.username} - {self.problem.title}"

    def get_status_display_html(self):
        status_styles = {
            'PD': 'badge badge-secondary',
            'CE': 'badge badge-warning',
            'AC': 'badge badge-success',
            'WA': 'badge badge-danger',
            'TLE': 'badge badge-warning',
            'MLE': 'badge badge-warning',
            'RE': 'badge badge-danger',
            'OLE': 'badge badge-warning',
            'PE': 'badge badge-info',
            'IE': 'badge badge-dark',
        }
        style = status_styles.get(self.status, 'badge badge-secondary')
        return f'<span class="{style}">{self.get_status_display()}</span>'


class SubmissionTestCase(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='test_case_results', verbose_name='提交记录')
    test_case = models.ForeignKey('problems.TestCase', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='测试用例')
    test_case_order = models.IntegerField(verbose_name='测试用例序号')
    status = models.CharField(max_length=3, choices=STATUS_CHOICES, verbose_name='评测状态')
    execution_time = models.IntegerField(null=True, blank=True, verbose_name='执行时间(ms)')
    memory_used = models.IntegerField(null=True, blank=True, verbose_name='使用内存(KB)')
    actual_output = models.TextField(blank=True, null=True, verbose_name='实际输出')
    expected_output = models.TextField(blank=True, null=True, verbose_name='预期输出')
    error_message = models.TextField(blank=True, null=True, verbose_name='错误信息')
    points = models.IntegerField(default=0, verbose_name='得分')

    class Meta:
        db_table = 'submission_test_cases'
        verbose_name = '提交测试用例结果'
        verbose_name_plural = '提交测试用例结果列表'
        ordering = ['test_case_order']

    def __str__(self):
        return f"提交 #{self.submission.id} - 测试用例 {self.test_case_order}"


class PlagiarismCheck(models.Model):
    submission1 = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='plagiarism_as_submission1', verbose_name='提交1')
    submission2 = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='plagiarism_as_submission2', verbose_name='提交2')
    similarity = models.FloatField(verbose_name='相似度')
    check_method = models.CharField(max_length=20, default='jaccard', verbose_name='检测方法')
    is_flagged = models.BooleanField(default=False, verbose_name='是否标记为可疑')
    checked_at = models.DateTimeField(auto_now_add=True, verbose_name='检测时间')

    class Meta:
        db_table = 'plagiarism_checks'
        verbose_name = '代码查重记录'
        verbose_name_plural = '代码查重记录列表'
        ordering = ['-similarity']
        unique_together = ['submission1', 'submission2']

    def __str__(self):
        return f"查重记录 #{self.id} - 相似度: {self.similarity:.2%}"
