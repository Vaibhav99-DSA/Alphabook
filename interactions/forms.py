from django import forms
from .models import Comment


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('content',)
        widgets = {
            'content': forms.TextInput(attrs={
                'class': 'form-input comment-input',
                'placeholder': 'Write a comment...',
                'maxlength': 1000,
            }),
        }
        labels = {
            'content': '',
        }
