from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
import re

from .models import Post


PASSWORD_RULES = {
    "length": "At least 8 characters",
    "uppercase": "At least one uppercase character (A-Z)",
    "lowercase": "At least one lowercase character (a-z)",
    "number": "At least one number (0-9)",
    "special": "At least one special character",
}


def password_rule_results(password):
    password = password or ""
    return {
        "length": len(password) >= 8,
        "uppercase": bool(re.search(r"[A-Z]", password)),
        "lowercase": bool(re.search(r"[a-z]", password)),
        "number": bool(re.search(r"[0-9]", password)),
        "special": bool(re.search(r"[^A-Za-z0-9]", password)),
    }


def validate_password_rules(password):
    failed = [
        PASSWORD_RULES[key]
        for key, is_valid in password_rule_results(password).items()
        if not is_valid
    ]
    if failed:
        raise ValidationError("Password must contain: " + ", ".join(failed))


def validate_unique_username_case_insensitive(username, instance=None):
    User = get_user_model()
    queryset = User.objects.filter(username__iexact=username)
    if instance and instance.pk:
        queryset = queryset.exclude(pk=instance.pk)
    if queryset.exists():
        raise ValidationError("A user with that username already exists.")
    return username


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = [
            "title",
            "excerpt",
            "body",
            "sources",
            "source_justification",
            "owner",
            "featured_image",
            "featured_image_alt",
            "status",
            "published_at",
        ]
        widgets = {
            "published_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "body": forms.Textarea(attrs={"class": "document-source"}),
            "sources": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "One source per line, for example: BBC Bitesize - https://www.bbc.co.uk/bitesize",
                }
            ),
            "source_justification": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Why did you choose these sources? How did they help?",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["published_at"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["owner"].queryset = get_user_model().objects.order_by("username")
        self.fields["owner"].label = "Author"
        if not self.user or not (self.user.is_staff or self.user.is_superuser):
            self.fields.pop("owner")


class ManagedUserCreationForm(UserCreationForm):
    is_staff = forms.BooleanField(required=False, label="Teacher user")
    is_superuser = forms.BooleanField(required=False, label="Admin user")

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email", "is_staff", "is_superuser")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {"data-password-rules": "true", "autocomplete": "new-password"}
        )
        self.fields["password2"].widget.attrs.update({"autocomplete": "new-password"})

    def clean_password1(self):
        password = self.cleaned_data.get("password1")
        validate_password_rules(password)
        return password

    def clean_username(self):
        return validate_unique_username_case_insensitive(self.cleaned_data["username"])

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("is_superuser"):
            user.is_staff = True
            user.is_superuser = True
        if commit:
            user.save()
        return user


class ManagedUserEditForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput,
        help_text="Leave blank to keep the current password.",
    )
    confirm_password = forms.CharField(required=False, widget=forms.PasswordInput)

    class Meta:
        model = get_user_model()
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "is_staff",
            "is_superuser",
            "is_active",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_staff"].label = "Teacher user"
        self.fields["is_superuser"].label = "Admin user"
        self.fields["password"].widget.attrs.update(
            {"data-password-rules": "true", "autocomplete": "new-password"}
        )
        self.fields["confirm_password"].widget.attrs.update({"autocomplete": "new-password"})

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password:
            validate_password_rules(password)
            if password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
        return cleaned_data

    def clean_username(self):
        return validate_unique_username_case_insensitive(
            self.cleaned_data["username"],
            instance=self.instance,
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if user.is_superuser:
            user.is_staff = True
        if commit:
            user.save()
        return user
