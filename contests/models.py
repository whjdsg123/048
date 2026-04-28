from django.db import models
from django.utils import timezone


CONTEST_STATUS_CHOICES = [
    ('upcoming', '即将开始'),
    ('running', '进行中'),
    ('ended', '已结束'),
]


class Contest(models.Model):
    title = models.CharField(max_length=200, verbose_name='比赛标题')
    description = models.TextField(blank=True, null=True, verbose_name='比赛描述')
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(verbose_name='结束时间')
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    password = models.CharField(max_length=100, blank=True, null=True, verbose_name='比赛密码')
    created_by = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, related_name='created_contests', verbose_name='创建者')
    problems = models.ManyToManyField('problems.Problem', related_name='contests', verbose_name='比赛题目')
    registered_users = models.ManyToManyField('users.User', through='ContestParticipation', related_name='contests', verbose_name='注册用户')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'contests'
        verbose_name = '比赛'
        verbose_name_plural = '比赛列表'
        ordering = ['-start_time']

    def __str__(self):
        return self.title

    @property
    def status(self):
        now = timezone.now()
        if now < self.start_time:
            return 'upcoming'
        elif self.start_time <= now <= self.end_time:
            return 'running'
        else:
            return 'ended'

    @property
    def duration(self):
        return self.end_time - self.start_time

    def is_user_registered(self, user):
        if not user.is_authenticated:
            return False
        return self.contestparticipation_set.filter(user=user).exists()


class ContestParticipation(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, verbose_name='比赛')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, verbose_name='用户')
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    total_score = models.IntegerField(default=0, verbose_name='总得分')
    total_penalty = models.IntegerField(default=0, verbose_name='总罚时')
    rank = models.IntegerField(null=True, blank=True, verbose_name='排名')
    last_submission_time = models.DateTimeField(null=True, blank=True, verbose_name='最后提交时间')

    class Meta:
        db_table = 'contest_participations'
        verbose_name = '比赛参赛记录'
        verbose_name_plural = '比赛参赛记录列表'
        unique_together = ['contest', 'user']
        ordering = ['-total_score', 'total_penalty', 'last_submission_time']

    def __str__(self):
        return f"{self.user.username} - {self.contest.title}"


class ContestProblem(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, verbose_name='比赛')
    problem = models.ForeignKey('problems.Problem', on_delete=models.CASCADE, verbose_name='题目')
    problem_order = models.IntegerField(verbose_name='题目序号')
    points = models.IntegerField(default=100, verbose_name='分值')
    letter = models.CharField(max_length=1, verbose_name='题目字母', default='A')

    class Meta:
        db_table = 'contest_problems'
        verbose_name = '比赛题目'
        verbose_name_plural = '比赛题目列表'
        unique_together = ['contest', 'problem']
        ordering = ['problem_order']

    def __str__(self):
        return f"{self.contest.title} - {self.letter}. {self.problem.title}"


class ContestSubmission(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, verbose_name='比赛')
    participation = models.ForeignKey(ContestParticipation, on_delete=models.CASCADE, related_name='contest_submissions', verbose_name='参赛记录')
    problem = models.ForeignKey(ContestProblem, on_delete=models.CASCADE, verbose_name='比赛题目')
    submission = models.OneToOneField('submissions.Submission', on_delete=models.CASCADE, verbose_name='提交记录')
    is_first_accepted = models.BooleanField(default=False, verbose_name='是否首次通过')
    wrong_attempts = models.IntegerField(default=0, verbose_name='错误尝试次数')
    penalty = models.IntegerField(default=0, verbose_name='罚时')
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')

    class Meta:
        db_table = 'contest_submissions'
        verbose_name = '比赛提交记录'
        verbose_name_plural = '比赛提交记录列表'
        ordering = ['submitted_at']

    def __str__(self):
        return f"{self.participation.user.username} - {self.problem.letter}"


class ContestRanking(models.Model):
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE, related_name='rankings', verbose_name='比赛')
    participation = models.OneToOneField(ContestParticipation, on_delete=models.CASCADE, verbose_name='参赛记录')
    rank = models.IntegerField(verbose_name='排名')
    total_score = models.IntegerField(default=0, verbose_name='总得分')
    total_penalty = models.IntegerField(default=0, verbose_name='总罚时')
    solved_problems = models.IntegerField(default=0, verbose_name='解决题目数')
    problem_statuses = models.JSONField(default=dict, verbose_name='各题目状态')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='最后更新时间')

    class Meta:
        db_table = 'contest_rankings'
        verbose_name = '比赛排名'
        verbose_name_plural = '比赛排名列表'
        ordering = ['rank']

    def __str__(self):
        return f"#{self.rank} - {self.participation.user.username}"
