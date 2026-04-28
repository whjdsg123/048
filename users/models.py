from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    nickname = models.CharField(max_length=50, blank=True, null=True, verbose_name='昵称')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='头像')
    bio = models.TextField(blank=True, null=True, verbose_name='个人简介')
    solved_problems = models.IntegerField(default=0, verbose_name='解决题目数')
    total_submissions = models.IntegerField(default=0, verbose_name='总提交数')
    rating = models.IntegerField(default=1500, verbose_name='Rating')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = '用户列表'
        ordering = ['-rating']

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        if not self.nickname:
            self.nickname = self.username
        super().save(*args, **kwargs)


class UserStatistics(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='statistics', verbose_name='用户')
    total_accepted = models.IntegerField(default=0, verbose_name='通过数')
    total_wrong_answer = models.IntegerField(default=0, verbose_name='错误答案数')
    total_time_limit_exceeded = models.IntegerField(default=0, verbose_name='超时数')
    total_memory_limit_exceeded = models.IntegerField(default=0, verbose_name='超内存数')
    total_runtime_error = models.IntegerField(default=0, verbose_name='运行时错误数')
    total_compile_error = models.IntegerField(default=0, verbose_name='编译错误数')
    contest_participations = models.IntegerField(default=0, verbose_name='参赛次数')
    best_rank = models.IntegerField(null=True, blank=True, verbose_name='最佳排名')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'user_statistics'
        verbose_name = '用户统计'
        verbose_name_plural = '用户统计列表'

    def __str__(self):
        return f"{self.user.username} 的统计"
