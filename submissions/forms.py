from django import forms
from .models import Submission
from problems.models import Problem


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ['language', 'code']
        widgets = {
            'code': forms.Textarea(attrs={
                'rows': 20,
                'class': 'form-control code-editor',
                'placeholder': '在此输入您的代码...'
            }),
            'language': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'language': '编程语言',
            'code': '代码',
        }

    def __init__(self, *args, **kwargs):
        problem = kwargs.pop('problem', None)
        super().__init__(*args, **kwargs)
        
        if problem:
            allowed_languages = problem.get_allowed_languages_list()
            language_choices = [
                (key, value) for key, value in Submission.LANGUAGE_CHOICES
                if key in allowed_languages
            ]
            self.fields['language'].choices = language_choices
