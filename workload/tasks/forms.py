from django import forms
from .models import Task, AuctionBid
from accounts.models import User


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'estimated_hours', 'deadline', 'assignee', 'is_auction']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'estimated_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
            'deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'assignee': forms.Select(attrs={'class': 'form-control'}),
            'is_auction': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, manager=None, **kwargs):
        super().__init__(*args, **kwargs)
        if manager:
            self.fields['assignee'].queryset = User.objects.filter(manager=manager)
            self.fields['assignee'].required = False


class SubtaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'estimated_hours', 'deadline', 'assignee', 'is_auction']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'estimated_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
            'deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'assignee': forms.Select(attrs={'class': 'form-control'}),
            'is_auction': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, manager=None, **kwargs):
        super().__init__(*args, **kwargs)
        if manager:
            self.fields['assignee'].queryset = User.objects.filter(manager=manager)
            self.fields['assignee'].required = False


class TaskEditForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'estimated_hours', 'deadline', 'assignee', 'status']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'estimated_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
            'deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'assignee': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, manager=None, **kwargs):
        super().__init__(*args, **kwargs)
        if manager:
            self.fields['assignee'].queryset = User.objects.filter(manager=manager)


class AuctionBidForm(forms.ModelForm):
    class Meta:
        model = AuctionBid
        fields = ['comment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Почему вы хотите взять эту задачу?'
            }),
        }


class TaskStatusForm(forms.Form):
    STATUS_CHOICES = [
        ('in_progress', 'В работе'),
        ('on_review', 'На проверке'),
        ('completed', 'Завершена'),
    ]
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )