# FaceAttend Pro 🚀

**FaceAttend Pro** is a modern, AI-powered biometric attendance management system built with Django. It leverages deep learning for real-time face recognition to automate the process of tracking attendance, ensuring high accuracy and eliminating "buddy punching."

![Face Recognition](https://img.shields.io/badge/AI-Face%20Recognition-blueviolet?style=for-the-badge&logo=probot)
![Django](https://img.shields.io/badge/Framework-Django-092E20?style=for-the-badge&logo=django)
![Python](https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge&logo=python)

## ✨ Key Features

-   **🤖 Biometric Registration**: Effortless user registration with face capture and neural profile initialization.
-   **👁️ Real-time Recognition**: Instant attendance marking using the `face_recognition` library (based on dlib).
-   **📊 Admin Dashboard**: Centralized control panel to manage users, view detailed attendance logs, and monitor platform statistics.
-   **📅 User Dashboard**: Personal portal for students to track their attendance history with an interactive calendar view.
-   **📧 Automated Reports**: Send daily attendance summaries directly to users via SMTP.
-   **⚙️ Highly Configurable**: Customize registration titles, departments, and extra data fields through the admin settings.
-   **🔒 Secure & Scalable**: Password hashing and session-based authentication for both users and administrators.

## 🛠️ Tech Stack

-   **Backend**: Python / Django
-   **Database**: SQLite (Default) / PostgreSQL compatible
-   **AI Engine**: `face_recognition` (Dlib-based deep learning models)
-   **Frontend**: HTML5, CSS3, JavaScript (Responsive UI)
-   **Mailing**: SMTP Integration

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- CMake (Required for `dlib`)
- A working webcam

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/FaceAttend-Pro.git
   cd FaceAttend-Pro
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Apply Migrations**:
   ```bash
   python manage.py migrate
   ```

4. **Run the Development Server**:
   ```bash
   python manage.py runserver
   ```

5. **Access the App**:
   Open `http://127.0.0.1:8000` in your browser.

## 📁 Project Structure

```text
├── face/               # Project configuration
├── myapp/              # Main application logic (Models, Views, URLs)
├── media/              # User-uploaded face captures
├── templates/          # HTML templates
├── manage.py           # Django management script
└── README.md           # Documentation
```

## 🛡️ Admin Access
- **Default Username**: `admin`
- **Default Password**: `admin123`
*(Note: Change these credentials in `myapp/views.py` or implement a proper SuperUser for production).*

## 📝 License
This project is licensed under the MIT License.
