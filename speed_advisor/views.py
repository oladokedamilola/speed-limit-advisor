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

# Prvacy Page
def privacy(request):
    """
    Render the privacy page.
    """
    return render(request, "general/privacy.html", context={
       
    })


# ----------------------------
# Dashboard / Overview
# ----------------------------
from django.db.models import Sum, Max, Count, F, Q, Case, When, Value, IntegerField
from django.contrib.humanize.templatetags.humanize import intcomma
from pprint import pprint
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect
from location.models import DriverSession, LocationRecord, DrivingAlert
from django.db.models.functions import TruncDate, ExtractHour
import json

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
    # Use user's ID as driver_id for session filtering (to match trips_view)
    driver_id = str(user.id)
    
    # Get completed sessions for this user (only those with end_time)
    completed_sessions = DriverSession.objects.filter(
        driver_id=driver_id, 
        end_time__isnull=False
    )
    
    # Total trips (only completed ones)
    total_trips = completed_sessions.count()

    # Total distance - sum from all completed sessions
    total_distance_result = completed_sessions.aggregate(
        total_distance=Sum('total_distance')
    )
    total_distance = total_distance_result['total_distance'] or 0.0

    # Total alerts - sum from all completed sessions
    total_alerts_result = completed_sessions.aggregate(
        total_alerts=Sum('total_alerts')
    )
    total_alerts = total_alerts_result['total_alerts'] or 0

    # Max speed - get the maximum from all completed sessions
    max_speed_result = completed_sessions.aggregate(
        max_speed=Max('max_speed')
    )
    max_speed = max_speed_result['max_speed'] or 0

    # --- Recent Trips ---
    recent_trips = completed_sessions.order_by('-start_time')[:5]

    # --- Alerts over time (chart) ---
    # Get alerts by date for the chart (last 7 days)
    alerts_by_date = DrivingAlert.objects.filter(
        location__driver_session__driver_id=driver_id,
        alert_triggered=True,
        created_at__gte=timezone.now() - timezone.timedelta(days=7)
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    # If no alert data, provide empty data for the chart
    if not alerts_by_date:
        alerts_over_time = {
            "labels": [],
            "data": []
        }
    else:
        alerts_over_time = {
            "labels": [alert['date'].strftime("%b %d") for alert in alerts_by_date],
            "data": [alert['count'] for alert in alerts_by_date]
        }

    # --- Speed Distribution Chart Data ---
    # Get speed distribution data from location records
    speed_distribution = LocationRecord.objects.filter(
        driver_session__driver_id=driver_id
    ).annotate(
        speed_bucket=Case(
            When(Q(speed_kmh__lt=30) | Q(speed_kmh__isnull=True), then=Value(0)),
            When(Q(speed_kmh__gte=30) & Q(speed_kmh__lt=60), then=Value(1)),
            When(Q(speed_kmh__gte=60) & Q(speed_kmh__lt=90), then=Value(2)),
            default=Value(3),
            output_field=IntegerField()
        )
    ).values('speed_bucket').annotate(
        count=Count('id')
    ).order_by('speed_bucket')
    
    # Format speed distribution data for chart
    speed_labels = ['0-30 km/h', '30-60 km/h', '60-90 km/h', '90+ km/h']
    speed_data = [0, 0, 0, 0]
    
    for item in speed_distribution:
        if 0 <= item['speed_bucket'] <= 3:
            speed_data[item['speed_bucket']] = item['count']
    
    speed_distribution_data = {
        "labels": speed_labels,
        "data": speed_data
    }

    # --- Distance Trends Chart Data ---
    # Get distance trends for the last 7 days
    distance_trends = completed_sessions.filter(
        end_time__gte=timezone.now() - timezone.timedelta(days=7)
    ).annotate(
        date=TruncDate('end_time')
    ).values('date').annotate(
        total_distance=Sum('total_distance')
    ).order_by('date')
    
    # Format distance trends data for chart
    distance_labels = []
    distance_data = []
    
    # Create a date range for the last 7 days
    date_range = [timezone.now().date() - timezone.timedelta(days=i) for i in range(6, -1, -1)]
    
    for date in date_range:
        distance_labels.append(date.strftime("%a"))
        # Find if there's data for this date
        daily_data = next((item for item in distance_trends if item['date'] == date), None)
        distance_data.append(daily_data['total_distance'] if daily_data else 0)
    
    distance_trends_data = {
        "labels": distance_labels,
        "data": distance_data
    }

    # --- Trip Frequency Chart Data ---
    # Get trip frequency by time of day
    trip_frequency = completed_sessions.annotate(
        hour=ExtractHour('start_time')
    ).values('hour').annotate(
        count=Count('id')
    ).order_by('hour')
    
    # Format trip frequency data for chart
    time_labels = ['Morning', 'Afternoon', ' Evening', 'Night']
    time_data = [0, 0, 0, 0]
    
    for item in trip_frequency:
        hour = item['hour']
        if 5 <= hour < 12:  # Morning: 5am-11:59am
            time_data[0] += item['count']
        elif 12 <= hour < 17:  # Afternoon: 12pm-4:59pm
            time_data[1] += item['count']
        elif 17 <= hour < 21:  # Evening: 5pm-8:59pm
            time_data[2] += item['count']
        else:  # Night: 9pm-4:59am
            time_data[3] += item['count']
    
    # If no trip frequency data, provide empty data
    if sum(time_data) == 0:
        trip_frequency_data = {
            "labels": [],
            "data": []
        }
    else:
        trip_frequency_data = {
            "labels": time_labels,
            "data": time_data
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
        "speed_distribution_data": json.dumps(speed_distribution_data),
        "distance_trends_data": json.dumps(distance_trends_data),
        "trip_frequency_data": json.dumps(trip_frequency_data),
        "alert_color": "#D32F2F"
    }

    # Debug print to check the summary card values
    print("Dashboard Summary Data:")
    pprint({
        "driver_id": driver_id,
        "total_trips": total_trips,
        "total_distance": total_distance,
        "total_alerts": total_alerts,
        "max_speed": max_speed,
        "completed_sessions_count": completed_sessions.count(),
        "all_sessions_count": DriverSession.objects.filter(driver_id=driver_id).count(),
        "has_alert_data": bool(alerts_by_date),
        "has_speed_data": any(speed_data),
        "has_distance_data": any(distance_data),
        "has_frequency_data": sum(time_data) > 0
    })

    return render(request, "user/dashboard.html", context)




# ----------------------------
# Live Drive / Real-Time Alerts
# ----------------------------

from location.models import DriverSession
from django.contrib.auth.decorators import login_required

@login_required
def live_drive_view(request):
    """
    Page for live driving info, speed, alerts, and map.
    WebSocket handles real-time updates.
    """
    driver_id = str(request.user.id) 

    session, created = DriverSession.objects.get_or_create(
        driver_id=driver_id,
        active=True,
    )

    return render(request, "user/live_drive.html", {
        "driver_session": session,
         "driver_id": driver_id,
    })

@login_required
def drive_simulation(request):
    """View for the drive simulation page"""
    driver_id = str(request.user.id)
    
    # Get or create a driver session for the simulation
    driver_session, created = DriverSession.objects.get_or_create(
        driver_id=driver_id,
        active=True,
        defaults={
            'total_distance': 0.0,
            'max_speed': 0.0,
            'total_alerts': 0
        }
    )
    
    context = {
        'driver_session': driver_session,
    }
    return render(request, 'user/drive-simulation.html', context)

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def end_session(request, session_id):
    try:
        session = DriverSession.objects.get(id=session_id, active=True)
        session.active = False
        session.end_time = timezone.now()
        session.save()
        return JsonResponse({"status": "ended"})
    except DriverSession.DoesNotExist:
        return JsonResponse({"error": "session not found or already inactive"}, status=404)



# ----------------------------
# My Trips / Trip History
# ----------------------------
from django.core.paginator import Paginator

@login_required
def trips_view(request):
    user = request.user
    trips_list = DriverSession.objects.filter(driver_id=user.id).order_by('-start_time')

    paginator = Paginator(trips_list, 10)  # 10 trips per page
    page_number = request.GET.get("page")
    trips = paginator.get_page(page_number)

    return render(request, "user/trips.html", {"trips": trips})


# ----------------------------
# Trip Detail / Replay
# ----------------------------
@login_required
def trip_detail_view(request, trip_id):
    user = request.user
    trip = get_object_or_404(DriverSession, id=trip_id, driver_id=user.id)
    locations = trip.locations.order_by('timestamp')
    return render(request, "user/trip_detail.html", {"trip": trip, "locations": locations})

# ----------------------------
# Settings / Profile
# ----------------------------
from datetime import datetime
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
import logging

logger = logging.getLogger(__name__)

@login_required
def settings_view(request):
    user = request.user

    if request.method == "POST":
        # Update fields from POST (use provided value or fallback to existing)
        user.full_name = request.POST.get("full_name", user.full_name)
        user.phone_number = request.POST.get("phone_number", user.phone_number)
        user.address = request.POST.get("address", user.address)
        user.bio = request.POST.get("bio", user.bio)

        # Parse date_of_birth safely
        dob = request.POST.get("date_of_birth", "")
        if dob:
            try:
                user.date_of_birth = datetime.strptime(dob, "%Y-%m-%d").date()
            except ValueError:
                messages.error(request, "Date of birth must be in YYYY-MM-DD format.")
                return render(request, "user/settings.html", {"user": user})

        # Handle profile image upload
        if "profile_image" in request.FILES and request.FILES["profile_image"]:
            user.profile_image = request.FILES["profile_image"]

        # Validate and save
        try:
            user.full_clean()   # run model validators and catch ValidationError
            user.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect("dashboard")
        except ValidationError as e:
            # Turn field-specific validation errors into flash messages
            for field, errors in e.message_dict.items():
                for err in errors:
                    messages.error(request, f"{field}: {err}")
        except Exception as e:
            # Unexpected error — log it and show a generic message
            logger.exception("Error saving user profile: %s", e)
            messages.error(request, "An unexpected error occurred while saving your profile. Please try again.")

    return render(request, "user/settings.html", {"user": user})


# ----------------------------
# Alerts Log
# ----------------------------
@login_required
def alerts_log_view(request):
    user = request.user
    alerts = LocationRecord.objects.filter(driver_session__driver_id=user.id).exclude(speed_kmh__isnull=True)
    alerts = alerts.filter(speed_kmh__gt=5)  # optional: filter actual overspeed records
    alerts = alerts.order_by('-timestamp')
    return render(request, "user/alerts.html", {"alerts": alerts})

# ----------------------------
# Statistics / Reports
# ----------------------------
import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def statistics_view(request):
    user = request.user
    trips = DriverSession.objects.filter(driver_id=user.id)

    # Collect statistics
    speed_vs_limit = []
    for trip in trips:
        for loc in trip.locations.all():
            speed_vs_limit.append({
                "timestamp": loc.timestamp.strftime("%H:%M"),
                "speed": loc.speed_kmh or 0,
                "limit": (
                    loc.road_segment.speedlimitrecord_set.last().limit_value
                    if hasattr(loc, "road_segment") and loc.road_segment.speedlimitrecord_set.exists()
                    else 0
                )
            })

    # Convert into JSON-safe lists
    speed_labels = [item["timestamp"] for item in speed_vs_limit]
    speed_data = [item["speed"] for item in speed_vs_limit]
    limit_data = [item["limit"] for item in speed_vs_limit]

    context = {
        "trips": trips,
        "speed_labels": json.dumps(speed_labels),
        "speed_data": json.dumps(speed_data),
        "limit_data": json.dumps(limit_data),
    }
    return render(request, "user/statistics.html", context)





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
