from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
import base64
import os
from django.conf import settings

from .models import Student, Attendance, SystemSettings
import datetime
from django.utils import timezone
import face_recognition
import numpy as np
import json
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.core.mail import send_mail

# Helper Functions
def get_calendar_data(attendances):
    """Prepares calendar mapping: 'YYYY-MM-DD' -> List of 'HH:MM AM/PM'"""
    calendar_mapping = {}
    for a in attendances:
        local_dt = timezone.localtime(a.timestamp)
        date_str = local_dt.strftime('%Y-%m-%d')
        time_str = local_dt.strftime('%I:%M %p')
        if date_str not in calendar_mapping:
            calendar_mapping[date_str] = []
        calendar_mapping[date_str].append(time_str)
    return calendar_mapping

# Create your views here.
def home(request):
    if request.session.get('student_id') is not None:
        if request.session.get('is_admin'):
            return redirect('admin_dashboard')
        return redirect('dashboard')
    return render(request, 'index.html')


def login_view(request):
    if request.method == 'POST':
        student_id_input = request.POST.get('username')
        password = request.POST.get('password')
        if student_id_input == 'admin' and password == 'admin123':
            request.session['student_id'] = -1
            request.session['student_name'] = 'System Administrator'
            request.session['is_admin'] = True
            return redirect('admin_dashboard')

        try:
            student = Student.objects.get(student_id=student_id_input)
            if student.check_my_password(password):
                # Store student info in session
                request.session['student_id'] = student.id
                request.session['student_name'] = student.full_name
                request.session['is_admin'] = False
                return redirect('dashboard')
            else:
                messages.error(request, "Invalid Student ID or Password")
        except Student.DoesNotExist:
            messages.error(request, "Invalid Student ID or Password")
        return render(request, 'login.html')
            
    return render(request, 'login.html')


def dashboard_view(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('login')
    
    try:
        student = Student.objects.get(id=student_id)
        attendances = Attendance.objects.filter(student=student).order_by('-timestamp')
        
        # Local Today's Date
        today_local = timezone.localtime(timezone.now()).date()
        today_str = today_local.strftime('%Y-%m-%d')
        
        # Check if marked today
        today_attendance = attendances.filter(timestamp__date=today_local).first()
        marked_today = today_attendance is not None
        today_time = timezone.localtime(today_attendance.timestamp).strftime('%I:%M %p') if marked_today else "Not marked"
        
        # Prepare dates for calendar (Unique list of local date strings)
        attendance_dates = list(set([timezone.localtime(a.timestamp).strftime('%Y-%m-%d') for a in attendances]))
        
        # Interactive Calendar Data
        calendar_mapping = get_calendar_data(attendances)
            
        context = {
            'student': student,
            'attendances': attendances,
            'total_attendance': attendances.count(),
            'marked_today': marked_today,
            'today_time': today_time,
            'calendar_data_json': json.dumps(calendar_mapping),
        }
        return render(request, 'dashboard.html', context)
    except Student.DoesNotExist:
        return redirect('login')


def logout_view(request):
    request.session.flush()
    return redirect('home')


def register_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        student_id = request.POST.get('student_id')
        department = request.POST.get('department')
        password = request.POST.get('password')
        face_path = request.POST.get('face_image_data') # This will now contain the filename

        student = Student.objects.create(
            full_name=full_name,
            email=email,
            phone=phone,
            student_id=student_id,
            department=department,
            password=password, # models.py will hash it in save()
            face_image_path=face_path
        )
        
        # Process Custom Fields
        settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
        extra_data = {}
        for field in settings_obj.get_custom_fields():
            field_name = field.get('name')
            if field_name:
                extra_data[field_name] = request.POST.get(field_name, '')
        student.set_extra_data(extra_data)
        student.save()

        # Calculate and store face encoding immediately
        student_image_path = os.path.join(settings.MEDIA_ROOT, 'face_captures', face_path)
        if os.path.exists(student_image_path):
            try:
                img = face_recognition.load_image_file(student_image_path)
                encodings = face_recognition.face_encodings(img)
                if encodings:
                    student.set_face_encoding(encodings[0])
                    student.save()
            except Exception as e:
                print(f"Error encoding face for {student.full_name}: {str(e)}")

        return HttpResponse(f"Account created successfully for {student.full_name}!")

    settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
    return render(request, 'register.html', {'settings': settings_obj})


@csrf_exempt
def save_face_capture(request):
    if request.method == 'POST' and request.FILES.get('face_image'):
        face_image = request.FILES['face_image']
        
        # Create media directory if it doesn't exist
        media_root = settings.MEDIA_ROOT
        face_captures_dir = os.path.join(media_root, 'face_captures')
        os.makedirs(face_captures_dir, exist_ok=True)
        
        # Save the file with a unique name
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"face_{timestamp}_{face_image.name}"
        file_path = os.path.join(face_captures_dir, filename)
        
        with open(file_path, 'wb') as f:
            for chunk in face_image.chunks():
                f.write(chunk)
        
        return JsonResponse({
            'success': True, 
            'message': 'Face image captured and saved successfully!',
            'filename': filename
        })
    

def admin_dashboard(request):
    if not request.session.get('is_admin'):
        return redirect('login')
    attendances = Attendance.objects.select_related('student').all().order_by('student__full_name', '-timestamp')
    total_users = Student.objects.count()
    today_count = Attendance.objects.filter(timestamp__date=timezone.now().date()).count()
    
    context = {
        'attendances': attendances,
        'total_users': total_users,
        'today_count': today_count,
    }
    return render(request, 'admin_dashboard.html', context)

def admin_users(request):
    if not request.session.get('is_admin'):
        return redirect('login')
    users = Student.objects.all().order_by('-created_at')
    return render(request, 'admin_users.html', {'users': users})

def admin_settings(request):
    if not request.session.get('is_admin'):
        return redirect('login')
    settings_obj, created = SystemSettings.objects.get_or_create(id=1)
    if request.method == 'POST':
        settings_obj.admin_email = request.POST.get('admin_email')
        settings_obj.smtp_server = request.POST.get('smtp_server')
        settings_obj.smtp_port = int(request.POST.get('smtp_port'))
        settings_obj.smtp_user = request.POST.get('smtp_user')
        settings_obj.smtp_password = request.POST.get('smtp_password')
        settings_obj.enable_reports = 'enable_reports' in request.POST
        settings_obj.registration_title = request.POST.get('registration_title')
        settings_obj.registration_subtitle = request.POST.get('registration_subtitle')
        settings_obj.registration_departments = request.POST.get('registration_departments')
        settings_obj.custom_fields = request.POST.get('custom_fields', '[]')
        settings_obj.save()
        messages.success(request, "Settings updated successfully!")
        return redirect('admin_settings')
        
    return render(request, 'admin_settings.html', {'settings': settings_obj})

def delete_attendance(request, att_id):
    if not request.session.get('is_admin'):
        return redirect('login')
    try:
        att = Attendance.objects.get(id=att_id)
        student_id = att.student.id
        att.delete()
        messages.success(request, "Attendance record deleted.")
        return redirect('admin_student_attendance', student_id=student_id)
    except Attendance.DoesNotExist:
        messages.error(request, "Record not found.")
    return redirect('admin_dashboard')

def admin_edit_user(request, user_id):
    if not request.session.get('is_admin'):
        return redirect('login')
    
    try:
        student = Student.objects.get(id=user_id)
        if request.method == 'POST':
            student.full_name = request.POST.get('fullname')
            student.email = request.POST.get('email')
            student.phone = request.POST.get('phone')
            student.student_id = request.POST.get('student_id')
            student.department = request.POST.get('department')
            
            settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
            extra_data = {}
            for field in settings_obj.get_custom_fields():
                field_name = field.get('name')
                if field_name:
                    extra_data[field_name] = request.POST.get(field_name, '')
            student.set_extra_data(extra_data)
            
            student.save()
            messages.success(request, f"Profile for {student.full_name} updated successfully.")
            return redirect('admin_users')
            
        settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
        custom_fields = settings_obj.get_custom_fields()
        extra_data = student.get_extra_data()
        for f in custom_fields:
            f['value'] = extra_data.get(f['name'], '')
            
        return render(request, 'admin_edit_user.html', {
            'student': student, 
            'settings': settings_obj,
            'custom_fields_with_values': custom_fields
        })
    except Student.DoesNotExist:
        messages.error(request, "Student not found.")
        return redirect('admin_users')

def delete_user(request, user_id):
    try:
        student = Student.objects.get(id=user_id)
        student.delete()
        messages.success(request, f"Student {student.full_name} and their logs deleted.")
    except Student.DoesNotExist:
        messages.error(request, "Student not found.")
    return redirect('admin_users')

def edit_profile(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('login')
    
    try:
        student = Student.objects.get(id=student_id)
        if request.method == 'POST':
            student.full_name = request.POST.get('fullname')
            student.email = request.POST.get('email')
            student.phone = request.POST.get('phone')
            student.student_id = request.POST.get('student_id')
            student.department = request.POST.get('department')
            
            settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
            extra_data = {}
            for field in settings_obj.get_custom_fields():
                field_name = field.get('name')
                if field_name:
                    extra_data[field_name] = request.POST.get(field_name, '')
            student.set_extra_data(extra_data)
            
            student.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('dashboard')
            
        settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
        custom_fields = settings_obj.get_custom_fields()
        extra_data = student.get_extra_data()
        for f in custom_fields:
            f['value'] = extra_data.get(f['name'], '')
            
        return render(request, 'edit_profile.html', {
            'student': student, 
            'settings': settings_obj,
            'custom_fields_with_values': custom_fields
        })
    except Student.DoesNotExist:
        return redirect('login')

from django.core.mail import get_connection

def send_reports(request):
    settings_obj = SystemSettings.objects.get_or_create(id=1)[0]
    if not settings_obj.enable_reports:
        return JsonResponse({'success': False, 'message': 'Email reports are disabled.'})
    
    # Configure dynamic connection
    try:
        connection = get_connection(
            backend='django.core.mail.backends.smtp.EmailBackend',
            host=settings_obj.smtp_server,
            port=settings_obj.smtp_port,
            username=settings_obj.smtp_user,
            password=settings_obj.smtp_password,
            use_tls=True,
            timeout=10
        )
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Failed to create connection: {str(e)}'})

    today = timezone.localtime(timezone.now()).date()
    students = Student.objects.all()
    sent_count = 0
    
    for student in students:
        # Get today's attendance logs for this student
        today_logs = Attendance.objects.filter(student=student, timestamp__date=today).order_by('timestamp')
        
        if today_logs.exists():
            times = ", ".join([timezone.localtime(log.timestamp).strftime('%I:%M %p') for log in today_logs])
            subject = f'Daily Attendance Report - {today.strftime("%b %d, %Y")}'
            message = f'Hello {student.full_name},\n\nYour attendance for today has been recorded at: {times}.\n\nTotal logs today: {today_logs.count()}\n\nThank you for using FaceAttend!'
            try:
                # Use the dynamic connection
                from django.core.mail import EmailMessage
                email_obj = EmailMessage(
                    subject, message, settings_obj.admin_email, [student.email],
                    connection=connection
                )
                email_obj.send()
                sent_count += 1
            except Exception as e:
                print(f"Error sending to {student.email}: {str(e)}")
            
    return JsonResponse({'success': True, 'message': f'Daily reports sent to {sent_count} students who attended today.'})


@csrf_exempt
def mark_attendance(request):
    if request.method == 'POST' and request.FILES.get('face_image'):
        face_image = request.FILES['face_image']
        
        # Save temporary image for face_recognition to load
        temp_path = os.path.join(settings.MEDIA_ROOT, 'temp_attendance.jpg')
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
        with open(temp_path, 'wb') as f:
            for chunk in face_image.chunks():
                f.write(chunk)
        
        try:
            # Load the captured image and get encodings
            captured_image = face_recognition.load_image_file(temp_path)
            captured_encodings = face_recognition.face_encodings(captured_image)
            
            if not captured_encodings:
                return JsonResponse({'success': False, 'message': 'No face detected in the capture.'})
            
            captured_encoding = captured_encodings[0]
            
            # Load all registered students with face images
            students = Student.objects.exclude(face_image_path__isnull=True).exclude(face_image_path='')
            
            print(f"--- Recognition Started ---")
            print(f"Total registered students to check: {len(students)}")
            
            best_match = None
            min_distance = 0.6 # Default tolerance
            
            for student in students:
                # Use stored encoding if available, otherwise calculate and store it
                student_encoding = student.get_face_encoding()
                
                if not student_encoding:
                    student_image_path = os.path.join(settings.MEDIA_ROOT, 'face_captures', student.face_image_path)
                    if not os.path.exists(student_image_path):
                        print(f"Skipping {student.full_name}: Image not found at {student_image_path}")
                        continue
                    
                    try:
                        registered_image = face_recognition.load_image_file(student_image_path)
                        registered_encodings = face_recognition.face_encodings(registered_image)
                        
                        if registered_encodings:
                            student_encoding = registered_encodings[0]
                            # Cache it in DB for next time
                            student.set_face_encoding(student_encoding)
                            student.save()
                        else:
                            continue
                    except Exception as e:
                        print(f"Error processing {student.full_name}: {str(e)}")
                        continue
                
                # Calculate numerical distance using stored or newly calculated encoding
                distance = face_recognition.face_distance([np.array(student_encoding)], captured_encoding)[0]
                print(f"Checking {student.full_name}: Distance = {distance:.4f}")
                
                # If distance is within tolerance and better than previous best
                if distance < min_distance:
                    min_distance = distance
                    best_match = student
            
            if best_match:
                student = best_match
                print(f"MATCH FOUND: {student.full_name} with distance {min_distance:.4f}")
                
                # Match found! Mark attendance (No duplicate block)
                Attendance.objects.create(student=student)
                return JsonResponse({
                    'success': True,
                    'message': f'Attendance marked for {student.full_name}',
                    'student_name': student.full_name
                })
            
            print("NO MATCH FOUND within tolerance.")
            return JsonResponse({'success': False, 'message': 'Face not recognized. Please try again or register.'})
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error during recognition: {str(e)}'})
        finally:
            # Cleanup temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    return JsonResponse({'success': False, 'message': 'No image received'})

def admin_student_attendance(request, student_id):
    if not request.session.get('is_admin'):
        return redirect('login')
    
    try:
        student = Student.objects.get(id=student_id)
        attendances = Attendance.objects.filter(student=student).order_by('-timestamp')
        
        # Heatmap data for last 30 days
        import datetime
        today = timezone.localtime(timezone.now()).date()
        active_days = []
        for i in range(30):
            check_date = today - datetime.timedelta(days=i)
            if Attendance.objects.filter(student=student, timestamp__date=check_date).exists():
                active_days.append(i)

        return render(request, 'admin_student_attendance.html', {
            'student': student,
            'attendances': attendances,
            'active_days': active_days,
            'range_30': range(30)
        })
    except Student.DoesNotExist:
        messages.error(request, "Student not found.")
        return redirect('admin_users')