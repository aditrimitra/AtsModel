import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ats_project.settings')
django.setup()

from django.contrib.auth.models import User
from attendance.models import Profile
from attendance.firebase_utils import add_subject

def seed():
    # 1. Create Admin
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        Profile.objects.create(user=admin, role='admin')
        print("Admin created: admin/admin123")
    
    # 2. Create Students
    students = [
        ('student_01', 's01@example.com', 'pass123'),
        ('student_02', 's02@example.com', 'pass123'),
        ('student_03', 's03@example.com', 'pass123'),
    ]
    
    for u, e, p in students:
        if not User.objects.filter(username=u).exists():
            user = User.objects.create_user(u, e, p)
            Profile.objects.create(user=user, role='student')
            print(f"Student created: {u}/{p}")

    # 3. Add Subjects to Firebase
    subjects = ['Mathematics', 'Physics', 'Computer Science', 'Literature']
    for s in subjects:
        add_subject(s)
        print(f"Subject added to Firebase: {s}")

if __name__ == "__main__":
    seed()
