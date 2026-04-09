from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django import forms

from .forms import RegisterForm
from .models import EmailOTP


# --- Login form (email as username input) ---
class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Enter email"})
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter password"})
    )


# --- Login view ---
class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailLoginForm


# --- Register view ---
def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)

            # Default Django User requires username, so set username = email
            user.username = user.email
            user.save()

            login(request, user)
            return redirect("user_dashboard")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile_view(request):
    return render(request, "accounts/profile.html")


# ---- OTP Login flow ----
def otp_request_view(request):
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()

        # Ensure user exists (create if not)
        user, created = User.objects.get_or_create(
            email=email,
            defaults={"username": email, "first_name": "", "last_name": ""}
        )
        # If user exists but username empty, fix it
        if user.username != email:
            user.username = email
            user.save()

        otp = EmailOTP.create_otp(email)

        send_mail(
            subject="Your Login OTP",
            message=f"Your OTP is {otp.code}. Valid for 10 minutes.",
            from_email=None,
            recipient_list=[email],
            fail_silently=False,
        )

        request.session["otp_email"] = email
        return redirect("otp_verify")

    return render(request, "accounts/otp_request.html")


def otp_verify_view(request):
    email = request.session.get("otp_email")
    if not email:
        return redirect("otp_request")

    if request.method == "POST":
        code = (request.POST.get("code") or "").strip()

        otp = EmailOTP.objects.filter(email=email, is_used=False).order_by("-created_at").first()
        if otp and otp.is_valid(code):
            otp.is_used = True
            otp.save()

            user = User.objects.get(email=email)
            login(request, user)

            request.session.pop("otp_email", None)
            return redirect("user_dashboard")

        return render(request, "accounts/otp_verify.html", {"email": email, "error": "Invalid/Expired OTP"})

    return render(request, "accounts/otp_verify.html", {"email": email})
