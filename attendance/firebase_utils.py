from firebase_admin import db


def get_db_ref(path='/'):
    return db.reference(path)


def get_subjects():
    """Returns dict of subjects from Firebase, or empty dict."""
    ref = get_db_ref('subjects')
    return ref.get() or {}


def add_subject(name):
    """Add a subject to Firebase."""
    ref = get_db_ref(f'subjects/{name}')
    ref.set({'name': name})


def mark_attendance_in_firebase(date, subject, attendance_data):
    """
    Save attendance to Firebase.
    attendance_data: { 'username': 'present'/'absent' }
    """
    ref = get_db_ref(f'attendance/{date}/{subject}')
    ref.set(attendance_data)


def get_student_attendance_detail(username, month_year):
    """
    Returns list of { date, subject, status } for a student in a given month.
    month_year format: 'YYYY-MM'
    """
    ref = get_db_ref('attendance')
    all_attendance = ref.get() or {}

    records = []
    for date, subjects in all_attendance.items():
        if date.startswith(month_year):
            for subject, students in subjects.items():
                if username in students:
                    records.append({
                        'date': date,
                        'subject': subject,
                        'status': students[username],
                    })
    records.sort(key=lambda x: (x['date'], x['subject']))
    return records


def get_attendance_stats(username, month_year):
    """
    Returns { present, absent, total, percentage } for a student this month.
    """
    records = get_student_attendance_detail(username, month_year)
    present = sum(1 for r in records if r['status'] == 'present')
    absent = sum(1 for r in records if r['status'] == 'absent')
    total = present + absent
    percentage = round((present / total) * 100, 1) if total > 0 else 0.0
    return {
        'present': present,
        'absent': absent,
        'total': total,
        'percentage': percentage,
    }


def get_subject_stats(username, month_year):
    """
    Returns per-subject attendance stats for a student.
    Returns list of { subject, present, absent, total, percentage }
    """
    records = get_student_attendance_detail(username, month_year)
    subject_map = {}
    for r in records:
        sub = r['subject']
        if sub not in subject_map:
            subject_map[sub] = {'present': 0, 'absent': 0}
        if r['status'] == 'present':
            subject_map[sub]['present'] += 1
        else:
            subject_map[sub]['absent'] += 1

    result = []
    for sub, counts in subject_map.items():
        total = counts['present'] + counts['absent']
        pct = round((counts['present'] / total) * 100, 1) if total > 0 else 0.0
        result.append({
            'subject': sub,
            'present': counts['present'],
            'absent': counts['absent'],
            'total': total,
            'percentage': pct,
        })
    return result


def get_attendance_for_date(date, subject):
    """
    Returns { username: status } for a specific date/subject.
    Used by admin to see already-marked attendance.
    """
    ref = get_db_ref(f'attendance/{date}/{subject}')
    return ref.get() or {}
