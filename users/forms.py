from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import get_user_model

CustomUser = get_user_model()

class BootstrapFormMixin:
    """Mixin to add 'form-control' Bootstrap class to all form fields."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            # For checkboxes or file inputs, use different classes
            if isinstance(field.widget, (forms.CheckboxInput, forms.ClearableFileInput)):
                field.widget.attrs.update({'class': 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control-file'})
            else:
                # Add 'form-control' to all other fields
                existing_classes = field.widget.attrs.get('class', '')
                classes = f'{existing_classes} form-control'.strip()
                field.widget.attrs['class'] = classes

class CustomUserCreationForm(BootstrapFormMixin, forms.ModelForm):
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"})
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"})
    )

    class Meta:
        model = CustomUser
        fields = ("email",)

    def clean_password2(self):
        pw1 = self.cleaned_data.get("password1")
        pw2 = self.cleaned_data.get("password2")
        if pw1 and pw2 and pw1 != pw2:
            raise forms.ValidationError("Passwords don't match")
        return pw2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user

class CustomAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

class EditProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['full_name', 'phone_number', 'address', 'bio', 'date_of_birth', 'profile_image']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # For date_of_birth use a better widget with Bootstrap classes
        self.fields['date_of_birth'].widget = forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'}
        )
        # For bio, use textarea with form-control class (already added by mixin)
        self.fields['bio'].widget = forms.Textarea(attrs={'rows': 3})
