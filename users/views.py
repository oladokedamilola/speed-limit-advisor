from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from .forms import CustomUserCreationForm, CustomAuthenticationForm, EditProfileForm
from django.http import JsonResponse  


def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registration successful. Please log in.")
            return redirect("login")  # Redirect to login after registration
        else:
            messages.error(request, "Registration failed. Please correct the errors below.")
    else:
        form = CustomUserCreationForm()
    return render(request, "auth/register.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()  # safer than re-authenticating manually
            login(request, user)
            
            if user.is_superuser:
                messages.success(request, f"Welcome Admin, {user.email}!")
                return redirect("/admin/")
            else:
                messages.success(request, f"Welcome, {user.email}!")
                return redirect("dashboard")
        else:
            messages.error(request, "Login failed. Please check your username and password.")
    else:
        form = CustomAuthenticationForm()
    return render(request, "auth/login.html", {"form": form})

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("login")  # Redirect to login page after logout
