import os
import logging
from flask import Flask
from flask_login import LoginManager
from models import db
from models import Admin, User
from werkzeug.security import generate_password_hash

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Initialize Flask application and SQLAlchemy
app = Flask(__name__)

# Configure application
app.secret_key = os.environ.get("SESSION_SECRET", "vehicle_parking_app_secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///parking.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# Initialize database with app
db.init_app(app)
app.app_context().push()

# Initialize Flask-Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# User loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    # Check if the user_id starts with 'admin_'
    if user_id.startswith('admin_'):
        admin_id = int(user_id[6:])
        return Admin.query.get(admin_id)
    else:
        return User.query.get(int(user_id))

# Create table and initial data
with app.app_context():
    try:
        # Create all tables
        db.create_all()
        
        # Create admin user if not exists
        admin = Admin.query.first()
        if not admin:
            admin = Admin(
                username="admin",
                email="admin@parkeasy.com",
                password_hash=generate_password_hash("admin123")
            )
            db.session.add(admin)
            db.session.commit()
            logger.info("Admin user created")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
    
# Import routes
import routes

# Template filters used in templates
@app.template_filter('format_datetime')
def format_datetime(value, format='%Y-%m-%d %H:%M:%S'):
    if value is None:
        return ""
    return value.strftime(format)

@app.template_filter('calculate_duration')
def calculate_duration(start_time, end_time):
    if start_time is None or end_time is None:
        return "N/A"
    duration = end_time - start_time
    hours = duration.total_seconds() / 3600
    return f"{hours:.2f} Hours"


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True, use_reloader=True)