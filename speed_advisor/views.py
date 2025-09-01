from django.shortcuts import render

# Home Page
def home(request):
    """
    Render the public Home page.
    """
    return render(request, "general/home.html", context={
        "page_title": "Welcome to DriveSense"
    })

# About Page
def about(request):
    """
    Render the About page.
    """
    return render(request, "general/about.html", context={
        "page_title": "About DriveSense"
    })


# Contact Page
def contact(request):
    """
    Render the Contact page.
    """
    return render(request, "general/contact.html", context={
        "page_title": "Contact Us"
    })

# FAQ Page
def terms(request):
    """
    Render the Terms page.
    """
    return render(request, "general/terms.html", context={
       
    })




from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect
from location.models import DriverSession, LocationRecord

# ----------------------------
# Dashboard / Overview
# ----------------------------
@login_required
def dashboard_view(request):
    user = request.user

    # --- Time & Day Greeting with Emoji ---
    now = timezone.localtime(timezone.now())
    hour = now.hour
    if 5 <= hour < 12:
        greeting = "Good Morning 🌅"
    elif 12 <= hour < 17:
        greeting = "Good Afternoon ☀️"
    elif 17 <= hour < 21:
        greeting = "Good Evening 🌇"
    else:
        greeting = "Hello 🌙"

    day_name = now.strftime("%A")
    greeting_message = f"{greeting}, {user.full_name or user.email}! Happy {day_name}!"

    # --- Summary Stats ---
    total_trips = DriverSession.objects.filter(driver_id=user.id).count()
    total_distance = sum([session.locations.last().speed_kmh or 0 for session in DriverSession.objects.filter(driver_id=user.id)])
    total_alerts = sum([session.total_alerts for session in DriverSession.objects.filter(driver_id=user.id)])
    max_speed = max([loc.speed_kmh for loc in LocationRecord.objects.filter(driver_session__driver_id=user.id) if loc.speed_kmh] or [0])

    # --- Recent Trips ---
    recent_trips = DriverSession.objects.filter(driver_id=user.id).order_by('-start_time')[:5]

    # --- Alerts over time (chart) ---
    alerts_over_time = {
        "labels": [session.start_time.strftime("%b %d") for session in recent_trips],
        "data": [session.total_alerts for session in recent_trips]
    }

    context = {
        "user": user,
        "greeting_message": greeting_message,
        "total_trips": total_trips,
        "total_distance": total_distance,
        "total_alerts": total_alerts,
        "max_speed": max_speed,
        "recent_trips": recent_trips,
        "alerts_over_time": alerts_over_time,
        "alert_color": "#D32F2F"
    }
    return render(request, "dashboard.html", context)


# ----------------------------
# Live Drive / Real-Time Alerts
# ----------------------------
@login_required
def live_drive_view(request):
    """
    Page for live driving info, speed, alerts, and map.
    WebSocket handles real-time updates.
    """
    return render(request, "live_drive.html")

# ----------------------------
# My Trips / Trip History
# ----------------------------
@login_required
def trips_view(request):
    user = request.user
    trips = DriverSession.objects.filter(driver_id=user.id).order_by('-start_time')
    return render(request, "trips.html", {"trips": trips})

# ----------------------------
# Trip Detail / Replay
# ----------------------------
@login_required
def trip_detail_view(request, trip_id):
    user = request.user
    trip = get_object_or_404(DriverSession, id=trip_id, driver_id=user.id)
    locations = trip.locations.order_by('timestamp')
    return render(request, "trip_detail.html", {"trip": trip, "locations": locations})

# ----------------------------
# Settings / Profile
# ----------------------------
@login_required
def settings_view(request):
    user = request.user
    if request.method == "POST":
        # Example: update profile fields
        user.full_name = request.POST.get("full_name", user.full_name)
        user.phone_number = request.POST.get("phone_number", user.phone_number)
        user.address = request.POST.get("address", user.address)
        user.bio = request.POST.get("bio", user.bio)
        user.date_of_birth = request.POST.get("date_of_birth", user.date_of_birth)
        if "profile_image" in request.FILES:
            user.profile_image = request.FILES["profile_image"]
        user.save()
        return redirect("settings")
    return render(request, "settings.html", {"user": user})

# ----------------------------
# Alerts Log
# ----------------------------
@login_required
def alerts_log_view(request):
    user = request.user
    alerts = LocationRecord.objects.filter(driver_session__driver_id=user.id).exclude(speed_kmh__isnull=True)
    alerts = alerts.filter(speed_kmh__gt=5)  # optional: filter actual overspeed records
    alerts = alerts.order_by('-timestamp')
    return render(request, "alerts.html", {"alerts": alerts})

# ----------------------------
# Statistics / Reports
# ----------------------------
@login_required
def statistics_view(request):
    user = request.user
    trips = DriverSession.objects.filter(driver_id=user.id)

    # Example statistics
    speed_vs_limit = []
    for trip in trips:
        for loc in trip.locations.all():
            speed_vs_limit.append({
                "timestamp": loc.timestamp.strftime("%H:%M"),
                "speed": loc.speed_kmh or 0,
                "limit": loc.road_segment.speedlimitrecord_set.last().limit_value if hasattr(loc, "road_segment") else None
            })

    context = {
        "trips": trips,
        "speed_vs_limit": speed_vs_limit
    }
    return render(request, "statistics.html", context)




from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from users.forms import EditProfileForm

@login_required
def edit_profile(request):
    user = request.user

    if request.method == 'POST':
        form = EditProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('edit_profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = EditProfileForm(instance=user)

    return render(request, 'user/edit_profile.html', {'form': form})
