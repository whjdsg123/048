from django.db import models
from django.utils import timezone
from taggit.managers import TaggableManager


class Discussion(models.Model):
    title = models.CharField(max_length=200, verbose_name='讨论标题')
    content = models.TextField(verbose_name='讨论内容')
    author = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='discussions', verbose_name='作者')
    problem = models.ForeignKey('problems.Problem', on_delete=models.SET_NULL, null=True, blank=True, related_name='discussions', verbose_name='相关题目')
    tags = TaggableManager(blank=True, verbose_name='标签')
    view_count = models.IntegerField(default=0, verbose_name='浏览数')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    reply_count = models.IntegerField(default=0, verbose_name='回复数')
    is_official = models.BooleanField(default=False, verbose_name='是否官方帖子')
    is_pinned = models.BooleanField(default=False, verbose_name='是否置顶')
    is_locked = models.BooleanField(default=False, verbose_name='是否锁定')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'discussions'
        verbose_name = '讨论'
        verbose_name_plural = '讨论列表'
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return self.title

    def increment_view_count(self):
        self.view_count += 1
        self.save(update_fields=['view_count'])


class DiscussionReply(models.Model):
    discussion = models.ForeignKey(Discussion, on_delete=models.CASCADE, related_name='replies', verbose_name='所属讨论')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children', verbose_name='父回复')
    content = models.TextField(verbose_name='回复内容')
    author = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='discussion_replies', verbose_name='作者')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    is_accepted = models.BooleanField(default=False, verbose_name='是否被采纳')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'discussion_replies'
        verbose_name = '讨论回复'
        verbose_name_plural = '讨论回复列表'
        ordering = ['created_at']

    def __str__(self):
        return f"回复 - {self.discussion.title[:30]}"


class Solution(models.Model):
    title = models.CharField(max_length=200, verbose_name='题解标题')
    content = models.TextField(verbose_name='题解内容')
    author = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='solutions', verbose_name='作者')
    problem = models.ForeignKey('problems.Problem', on_delete=models.CASCADE, related_name='solutions', verbose_name='相关题目')
    language = models.CharField(max_length=20, blank=True, null=True, verbose_name='编程语言')
    code = models.TextField(blank=True, null=True, verbose_name='代码示例')
    tags = TaggableManager(blank=True, verbose_name='标签')
    view_count = models.IntegerField(default=0, verbose_name='浏览数')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    comment_count = models.IntegerField(default=0, verbose_name='评论数')
    is_official = models.BooleanField(default=False, verbose_name='是否官方题解')
    is_pinned = models.BooleanField(default=False, verbose_name='是否置顶')
    is_approved = models.BooleanField(default=True, verbose_name='是否已审核')
    difficulty_rating = models.IntegerField(blank=True, null=True, verbose_name='难度自评')
    time_complexity = models.CharField(max_length=50, blank=True, null=True, verbose_name='时间复杂度')
    space_complexity = models.CharField(max_length=50, blank=True, null=True, verbose_name='空间复杂度')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'solutions'
        verbose_name = '题解'
        verbose_name_plural = '题解列表'
        ordering = ['-is_pinned', '-like_count', '-created_at']

    def __str__(self):
        return self.title

    def increment_view_count(self):
        self.view_count += 1
        self.save(update_fields=['view_count'])


class SolutionComment(models.Model):
    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name='comments', verbose_name='所属题解')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children', verbose_name='父评论')
    content = models.TextField(verbose_name='评论内容')
    author = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='solution_comments', verbose_name='作者')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'solution_comments'
        verbose_name = '题解评论'
        verbose_name_plural = '题解评论列表'
        ordering = ['created_at']

    def __str__(self):
        return f"评论 - {self.solution.title[:30]}"


class DiscussionLike(models.Model):
    discussion = models.ForeignKey(Discussion, on_delete=models.CASCADE, related_name='likes', verbose_name='讨论')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='discussion_likes', verbose_name='用户')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        db_table = 'discussion_likes'
        verbose_name = '讨论点赞'
        verbose_name_plural = '讨论点赞列表'
        unique_together = ['discussion', 'user']

    def __str__(self):
        return f"{self.user.username} 点赞了 {self.discussion.title[:20]}"


class SolutionLike(models.Model):
    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name='likes', verbose_name='题解')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='solution_likes', verbose_name='用户')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        db_table = 'solution_likes'
        verbose_name = '题解点赞'
        verbose_name_plural = '题解点赞列表'
        unique_together = ['solution', 'user']

    def __str__(self):
        return f"{self.user.username} 点赞了 {self.solution.title[:20]}"
