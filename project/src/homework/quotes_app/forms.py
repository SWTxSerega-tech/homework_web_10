from django import forms
from django.contrib.auth.models import User

class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    password_confirm = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")
        if password != password_confirm:
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data

class AuthorMongoForm(forms.Form):
    fullname = forms.CharField(max_length=255)
    born_date = forms.CharField(max_length=100, required=False)
    born_location = forms.CharField(max_length=255, required=False)
    description = forms.CharField(widget=forms.Textarea, required=False)

class QuoteMongoForm(forms.Form):
    quote = forms.CharField(widget=forms.Textarea)
    author_id = forms.ChoiceField(choices=[])
    tags_input = forms.CharField(max_length=255, required=False, label="Tags (comma separated)")

    def __init__(self, *args, **kwargs):
        authors = kwargs.pop('authors', [])
        super().__init__(*args, **kwargs)
        self.fields['author_id'].choices = [(str(a['_id']), a['fullname']) for a in authors]