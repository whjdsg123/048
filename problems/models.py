from django.db import models
from django.utils import timezone
from taggit.managers import TaggableManager


DIFFICULTY_CHOICES = [
    ('easy', '简单'),
    ('medium', '中等'),
    ('hard', '困难'),
]

LANGUAGE_CHOICES = [
    ('cpp', 'C++'),
    ('c', 'C'),
    ('java', 'Java'),
    ('python', 'Python'),
]


class Problem(models.Model):
    title = models.CharField(max_length=200, verbose_name='题目标题')
    description = models.TextField(verbose_name='题目描述')
    input_description = models.TextField(verbose_name='输入说明')
    output_description = models.TextField(verbose_name='输出说明')
    sample_input = models.TextField(blank=True, null=True, verbose_name='样例输入')
    sample_output = models.TextField(blank=True, null=True, verbose_name='样例输出')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='easy', verbose_name='难度')
    time_limit = models.IntegerField(default=1000, verbose_name='时间限制(ms)')
    memory_limit = models.IntegerField(default=256, verbose_name='内存限制(MB)')
    allowed_languages = models.CharField(max_length=100, default='cpp,c,java,python', verbose_name='允许的语言')
    tags = TaggableManager(blank=True, verbose_name='标签')
    total_submissions = models.IntegerField(default=0, verbose_name='总提交数')
    total_accepted = models.IntegerField(default=0, verbose_name='通过数')
    author = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='authored_problems', verbose_name='作者')
    is_public = models.BooleanField(default=True, verbose_name='是否公开')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'problems'
        verbose_name = '题目'
        verbose_name_plural = '题目列表'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.id}. {self.title}"

    @property
    def acceptance_rate(self):
        if self.total_submissions == 0:
            return 0
        return round(self.total_accepted / self.total_submissions * 100, 2)

    def get_allowed_languages_list(self):
        return [lang.strip() for lang in self.allowed_languages.split(',')]


class TestCase(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='test_cases', verbose_name='所属题目')
    input_data = models.TextField(verbose_name='输入数据')
    expected_output = models.TextField(verbose_name='预期输出')
    is_sample = models.BooleanField(default=False, verbose_name='是否为样例')
    points = models.IntegerField(default=10, verbose_name='分值')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'test_cases'
        verbose_name = '测试用例'
        verbose_name_plural = '测试用例列表'
        ordering = ['id']

    def __str__(self):
        return f"测试用例 {self.id} - 题目 {self.problem.id}"


class ProblemHint(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='hints', verbose_name='所属题目')
    content = models.TextField(verbose_name='提示内容')
    order = models.IntegerField(default=0, verbose_name='显示顺序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'problem_hints'
        verbose_name = '题目提示'
        verbose_name_plural = '题目提示列表'
        ordering = ['order']

    def __str__(self):
        return f"提示 {self.id} - 题目 {self.problem.id}"
