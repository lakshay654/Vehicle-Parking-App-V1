from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from utils import get_current_time

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=get_current_time)
    is_blocked = db.Column(db.Boolean, default=False)
    
    # Relationships
    reservations = db.relationship('Reservation', backref='user', lazy=True, cascade="all, delete-orphan")
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return str(self.id)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Admin(UserMixin, db.Model):
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)


    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        # Prefix with 'admin_' to distinguish from regular users
        return f'admin_{self.id}'
    
    def __repr__(self):
        return f'<Admin {self.username}>'

class ParkingLot(db.Model):
    __tablename__ = 'parking_lots'
    
    id = db.Column(db.Integer, primary_key=True)
    location_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    address = db.Column(db.String(200), nullable=False)
    pin_code = db.Column(db.String(20), nullable=False)
    number_of_spots = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=get_current_time)
    
    # Relationships
    spots = db.relationship('ParkingSpot', backref='lot', lazy=True, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<ParkingLot {self.location_name}>'
    
    def get_available_spots_count(self):
        return ParkingSpot.query.filter_by(lot_id=self.id, status='A').count()
    
    def get_occupied_spots_count(self):
        return ParkingSpot.query.filter_by(lot_id=self.id, status='O').count()

class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'
    
    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False)
    spot_number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(1), default='A', nullable=False)  # 'A' for Available, 'O' for Occupied
    created_at = db.Column(db.DateTime, default=get_current_time)
    
    # Relationships
    reservations = db.relationship('Reservation', backref='spot', lazy=True, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<ParkingSpot {self.id} in Lot {self.lot_id}>'
    
    def get_current_reservation(self):
        return Reservation.query.filter_by(spot_id=self.id, leaving_timestamp=None).first()

class Reservation(db.Model):
    __tablename__ = 'reservations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spots.id'), nullable=False)
    parking_timestamp = db.Column(db.DateTime, default=get_current_time)
    leaving_timestamp = db.Column(db.DateTime, nullable=True)
    parking_cost = db.Column(db.Float, nullable=True)
    
    def __repr__(self):
        return f'<Reservation {self.id} by User {self.user_id}>'
    
    def calculate_cost(self):
        if not self.leaving_timestamp:
            return 0
            
        # Get the price from the associated parking lot
        parking_spot = ParkingSpot.query.get(self.spot_id)
        if not parking_spot:
            return 0
            
        parking_lot = ParkingLot.query.get(parking_spot.lot_id)
        if not parking_lot:
            return 0
            
        # Calculate duration in hours
        duration = (self.leaving_timestamp - self.parking_timestamp).total_seconds() / 3600
        
        # Calculate cost (price per hour * duration)
        return parking_lot.price * duration
