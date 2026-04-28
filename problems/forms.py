from django import forms
from .models import Problem, TestCase
from taggit.forms import TagWidget


class ProblemForm(forms.ModelForm):
    class Meta:
        model = Problem
        fields = ['title', 'description', 'input_description', 'output_description',
                  'sample_input', 'sample_output', 'difficulty', 'time_limit',
                  'memory_limit', 'allowed_languages', 'tags', 'is_public']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 8, 'class': 'markdown-editor'}),
            'input_description': forms.Textarea(attrs={'rows': 4}),
            'output_description': forms.Textarea(attrs={'rows': 4}),
            'sample_input': forms.Textarea(attrs={'rows': 4}),
            'sample_output': forms.Textarea(attrs={'rows': 4}),
            'tags': TagWidget(attrs={'class': 'form-control'}),
        }
        labels = {
            'title': '题目标题',
            'description': '题目描述',
            'input_description': '输入说明',
            'output_description': '输出说明',
            'sample_input': '样例输入',
            'sample_output': '样例输出',
            'difficulty': '难度',
            'time_limit': '时间限制(ms)',
            'memory_limit': '内存限制(MB)',
            'allowed_languages': '允许的语言(逗号分隔)',
            'tags': '标签',
            'is_public': '是否公开',
        }


class TestCaseForm(forms.ModelForm):
    class Meta:
        model = TestCase
        fields = ['input_data', 'expected_output', 'is_sample', 'points']
        widgets = {
            'input_data': forms.Textarea(attrs={'rows': 6, 'class': 'form-control'}),
            'expected_output': forms.Textarea(attrs={'rows': 6, 'class': 'form-control'}),
        }
        labels = {
            'input_data': '输入数据',
            'expected_output': '预期输出',
            'is_sample': '是否为样例',
            'points': '分值',
        }
