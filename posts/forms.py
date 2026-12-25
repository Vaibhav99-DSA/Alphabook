from django import forms
from .models import Post


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ('caption', 'image')
        widgets = {
            'caption': forms.Textarea(attrs={
                'class': 'form-input post-textarea',
                'rows': 3,
                'placeholder': "What's on your mind? Share updates, ideas, or #hashtags...",
                'maxlength': 2000,
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-file-input',
                'accept': 'image/jpeg,image/png,image/gif,image/webp',
            }),
        }
        labels = {
            'caption': '',
            'image': '',
        }

    def clean(self):
        cleaned_data = super().clean()
        caption = (cleaned_data.get('caption') or '').strip()
        image = cleaned_data.get('image')
        if not caption and not image:
            raise forms.ValidationError('A post must contain a caption, an image, or both.')
        return cleaned_data
