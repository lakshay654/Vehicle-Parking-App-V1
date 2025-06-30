# Vehicle-Parking-App-V1
A Flask-based multi-user Vehicle Parking App developed as project of the Modern Application Development I course.

---

### Description

A multi-user web application to manage vehicle parking efficiently across multiple parking lots. It includes role-based dashboards for Admins and Users, real-time analytics, automatic booking and cost calculations. Built with Flask and SQLite.

### Features	

- Role-based access: Admin and User
- Admins can:
  - Create and manage parking lots
  - Monitor real-time parking spot status
  - View analytics via charts (occupancy, cost, duration)
- Users can:
  - Register and log in securely
  - View available spots and book automatically
  - Release spots and view parking history
- Responsive UI with Bootstrap
- Charts implemented using JavaScript
- Secure password hashing with Werkzeug

### Setup Instructions

1. Clone the repository:

   * git clone [https://github.com/21f3001076/Vehicle-Parking-App-V1.git](https://github.com/21f3001076/Vehicle-Parking-App-V1.git)
   * cd Vehicle-Parking-App-V1
2. Create a virtual environment and activate it:

   * python -m venv venv
   * venv\Scripts\activate
3. Install dependencies:

   * pip install -r requirements.txt
4. Run the application:

   * python app.py
5. Open in browser:

   * http://localhost:8000 or http://127.0.0.1:8000
6. Test The application, Admin Credentials defined in app.py

### Author

- Lakshay
- Roll No: 21f3001076
- Email: 21f3001076@ds.study.iitm.ac.in
