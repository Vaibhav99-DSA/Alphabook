import os

from django import forms
from django.conf import settings
from PIL import Image, UnidentifiedImageError

from .models import Story

ALLOWED_STORY_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_STORY_FORMATS = {'JPEG', 'PNG', 'WEBP'}


class StoryForm(forms.ModelForm):
    class Meta:
        model = Story
        fields = ['image', 'caption']
        widgets = {
            'caption': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Add a short caption (optional)...',
                'maxlength': 220,
            }),
            'image': forms.FileInput(attrs={
                'class': 'story-file-input',
                'accept': 'image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp',
            }),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if not image:
            raise forms.ValidationError('Please select an image for your story.')

        max_size = getattr(settings, 'MAX_IMAGE_UPLOAD_SIZE', 5 * 1024 * 1024)
        if image.size > max_size:
            raise forms.ValidationError(
                f'Image file is too large ({image.size / (1024 * 1024):.1f} MB). Maximum allowed size is 5 MB.'
            )

        ext = os.path.splitext(image.name)[1].lower()
        if ext not in ALLOWED_STORY_EXTENSIONS:
            raise forms.ValidationError(
                'Unsupported file type. Please upload a JPG, JPEG, PNG, or WebP image.'
            )

        try:
            image.seek(0)
            with Image.open(image) as img:
                img.verify()
                if img.format not in ALLOWED_STORY_FORMATS:
                    raise forms.ValidationError(
                        'Invalid image format. Please upload a valid JPG, PNG, or WebP image.'
                    )
            image.seek(0)
        except (UnidentifiedImageError, OSError, SyntaxError):
            raise forms.ValidationError(
                'The uploaded file is not a valid image. Please try another file.'
            )

        return image
