from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages as django_messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.models import User
from .models import Profile
from .firebase_utils import (
    get_subjects, mark_attendance_in_firebase, get_attendance_stats,
    get_student_attendance_detail, get_subject_stats, get_attendance_for_date,
    add_subject,
)
import datetime


# ─── Authentication ─────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            django_messages.success(request, f'Welcome back, {user.username}!')
            return _redirect_by_role(user)
        else:
            django_messages.error(request, 'Invalid username or password. Please try again.')
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    django_messages.info(request, 'You have been logged out.')
    return redirect('login')


def _redirect_by_role(user):
    try:
        profile = Profile.objects.get(user=user)
        if profile.role == 'admin':
            return redirect('admin_dashboard')
    except Profile.DoesNotExist:
        pass
    return redirect('student_dashboard')


# ─── Admin Views ─────────────────────────────────────────────────────────────────

@login_required
def admin_dashboard(request):
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'admin':
            return redirect('student_dashboard')
    except Profile.DoesNotExist:
        return redirect('student_dashboard')

    subjects = get_subjects()
    students = User.objects.filter(profile__role='student').order_by('username')
    today = datetime.date.today().strftime('%Y-%m-%d')

    # Pre-load existing attendance for today if a subject is selected via GET param
    selected_subject = request.GET.get('subject', '')
    selected_date = request.GET.get('date', today)
    existing_attendance = {}
    if selected_subject:
        existing_attendance = get_attendance_for_date(selected_date, selected_subject)

    context = {
        'subjects': subjects,
        'students': students,
        'today': today,
        'selected_subject': selected_subject,
        'selected_date': selected_date,
        'existing_attendance': existing_attendance,
        'page': 'attendance',
    }
    return render(request, 'admin_dashboard.html', context)


@login_required
def mark_attendance_view(request):
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'admin':
            return redirect('student_dashboard')
    except Profile.DoesNotExist:
        return redirect('student_dashboard')

    if request.method == 'POST':
        subject = request.POST.get('subject', '').strip()
        date = request.POST.get('date', '').strip()

        if not subject or not date:
            django_messages.error(request, 'Please select both subject and date.')
            return redirect('admin_dashboard')

        attendance_data = {}
        students = User.objects.filter(profile__role='student')
        for student in students:
            key = f'student_{student.username}'
            status = request.POST.get(key, 'absent')
            attendance_data[student.username] = status

        mark_attendance_in_firebase(date, subject, attendance_data)
        django_messages.success(request, f'✅ Attendance saved for {subject} on {date}.')
        return redirect('admin_dashboard')

    return redirect('admin_dashboard')


@login_required
def add_subject_view(request):
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'admin':
            return redirect('student_dashboard')
    except Profile.DoesNotExist:
        return redirect('student_dashboard')

    if request.method == 'POST':
        subject_name = request.POST.get('subject_name', '').strip()
        if subject_name:
            add_subject(subject_name)
            django_messages.success(request, f'Subject "{subject_name}" added successfully.')
        else:
            django_messages.error(request, 'Subject name cannot be empty.')
    return redirect('admin_dashboard')


@login_required
def admin_students(request):
    """Admin view to see all students and their current month attendance summary."""
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'admin':
            return redirect('student_dashboard')
    except Profile.DoesNotExist:
        return redirect('student_dashboard')

    month_year = datetime.date.today().strftime('%Y-%m')
    students = User.objects.filter(profile__role='student').order_by('username')
    student_stats = []
    for student in students:
        stats = get_attendance_stats(student.username, month_year)
        student_stats.append({
            'student': student,
            'stats': stats,
        })

    context = {
        'student_stats': student_stats,
        'month_name': datetime.date.today().strftime('%B %Y'),
        'page': 'students',
    }
    return render(request, 'admin_students.html', context)


# ─── Student Views ────────────────────────────────────────────────────────────────

@login_required
def student_dashboard(request):
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role == 'admin':
            return redirect('admin_dashboard')
    except Profile.DoesNotExist:
        pass

    today = datetime.date.today()
    month_year = today.strftime('%Y-%m')
    username = request.user.username

    overall_stats = get_attendance_stats(username, month_year)
    subject_stats = get_subject_stats(username, month_year)
    daily_records = get_student_attendance_detail(username, month_year)

    context = {
        'stats': overall_stats,
        'subject_stats': subject_stats,
        'daily_records': daily_records,
        'month_name': today.strftime('%B %Y'),
        'page': 'dashboard',
    }
    return render(request, 'student_dashboard.html', context)


@login_required
def send_query(request):
    if request.method == 'POST':
        query_subject = request.POST.get('query_subject', 'General Query').strip()
        message_body = request.POST.get('message', '').strip()

        if not message_body:
            django_messages.error(request, 'Message cannot be empty.')
            return redirect('student_dashboard')

        full_message = (
            f"Student Name: {request.user.get_full_name() or request.user.username}\n"
            f"Username: {request.user.username}\n"
            f"Email: {request.user.email}\n\n"
            f"Message:\n{message_body}"
        )

        try:
            send_mail(
                subject=f'[ATS Query] {query_subject} — {request.user.username}',
                message=full_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.UNIVERSITY_EMAIL],
                fail_silently=False,
            )
            django_messages.success(request, '✅ Your query has been sent to the university successfully!')
        except Exception as e:
            django_messages.error(request, f'Failed to send query. Please try again later.')

        return redirect('student_dashboard')

    return redirect('student_dashboard')
