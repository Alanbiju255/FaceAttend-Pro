from django.db import models
from django.contrib.auth.hashers import make_password, check_password
import json

class Student(models.Model):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    student_id = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=100)
    password = models.CharField(max_length=255)
    face_image_path = models.CharField(max_length=500, blank=True, null=True)
    face_encoding = models.TextField(blank=True, null=True) # Stores JSON array of 128 floats
    extra_data = models.TextField(default='{}', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Hash password if it's not already hashed (very basic check)
        if self.password and not (self.password.startswith('pbkdf2_sha256$') or 
                                 self.password.startswith('bcrypt') or 
                                 self.password.startswith('argon2')):
            self.password = make_password(self.password)
        super().save(*args, **kwargs)

    def check_my_password(self, raw_password):
        return check_password(raw_password, self.password)

    def get_face_encoding(self):
        if self.face_encoding:
            return json.loads(self.face_encoding)
        return None

    def set_face_encoding(self, encoding_list):
        self.face_encoding = json.dumps(list(encoding_list))

    def get_extra_data(self):
        try:
            return json.loads(self.extra_data) if self.extra_data else {}
        except:
            return {}

    def set_extra_data(self, data_dict):
        self.extra_data = json.dumps(data_dict)

    def __str__(self):
        return f"{self.full_name} ({self.student_id})"

class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.full_name} - {self.timestamp}"

class SystemSettings(models.Model):
    admin_email = models.EmailField(default='admin@faceattend.com')
    smtp_server = models.CharField(max_length=255, default='smtp.gmail.com')
    smtp_port = models.IntegerField(default=587)
    smtp_user = models.CharField(max_length=255, blank=True, null=True)
    smtp_password = models.CharField(max_length=255, blank=True, null=True)
    enable_reports = models.BooleanField(default=True)
    
    # Registration Page Settings
    registration_title = models.CharField(max_length=255, default='Identity Registration')
    registration_subtitle = models.TextField(default='Initialize your neural profile for secure access.')
    registration_departments = models.TextField(default='IT,HR,Operations,Finance,Marketing')
    custom_fields = models.TextField(default='[]', blank=True, null=True)

    def get_departments(self):
        return [d.strip() for d in self.registration_departments.split(',') if d.strip()]

    def get_custom_fields(self):
        try:
            return json.loads(self.custom_fields) if self.custom_fields else []
        except:
            return []

    def __str__(self):
        return "System Settings"
