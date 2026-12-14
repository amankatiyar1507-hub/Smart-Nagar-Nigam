from django import forms
from .models import Grievance

class ComplaintCreateForm(forms.ModelForm):
    class Meta:
        model = Grievance
        fields = ['category', 'ward', 'title', 'description', 'photo']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-control'}),
            'ward': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
        }

class ComplaintUpdateForm(forms.ModelForm):
    class Meta:
        model = Grievance
        fields = ['status', 'assigned_officer', 'citizen_feedback', 'rating', 'before_image', 'after_image']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'assigned_officer': forms.Select(attrs={'class': 'form-control'}),
            'citizen_feedback': forms.Textarea(attrs={'class': 'form-control'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'before_image': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
            'after_image': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
        }


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Grievance
        fields = ['citizen_feedback', 'rating']
        widgets = {
            'citizen_feedback': forms.Textarea(attrs={'class': 'form-control'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
        }   
        