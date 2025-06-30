from flask import current_app as app
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from sqlalchemy import func
import logging
from functools import wraps
from datetime import datetime, timedelta
from werkzeug.security import check_password_hash
from models import db
from models import User, Admin, ParkingLot, ParkingSpot, Reservation
from utils import get_current_time


# Configure logging
logger = logging.getLogger(__name__)

# Decorator for admin-only routes
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.get_id().startswith('admin_'):
            flash('You need admin privileges to access this page.', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


# Home Page
@app.route('/')
def index():
    return render_template('index.html')

# -----------------------------User Authentication Routes-------------------------------
# Register
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('user_dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validate form data
        if not username or not email or not password:
            flash('All fields are required', 'danger')
            return render_template('register.html')
            
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('register.html')
            
        # Check if username or email already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return render_template('register.html')
            
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'danger')
            return render_template('register.html')
            
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('Registration successful! You can now login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Registration error: {str(e)}")
            flash('An error occurred during registration', 'danger')
            
    return render_template('register.html')

# User Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('user_dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Both username and password are required', 'danger')
            return render_template('login.html')
            
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            # Check if user is blocked
            if user.is_blocked:
                flash('Your account has been blocked. Please contact the administrator.', 'danger')
                return render_template('login.html')
            
            login_user(user)
            next_page = request.args.get('next')
            flash('Logged in successfully', 'success')
            return redirect(next_page or url_for('user_dashboard'))
        else:
            flash('Invalid username or password', 'danger')
            
    return render_template('login.html')

# Admin Login
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated and current_user.get_id().startswith('admin_'):
        return redirect(url_for('admin_dashboard'))
        
    if request.method == 'POST':    
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Both username and password are required', 'danger')
            return redirect(url_for('login'))
            
        admin = Admin.query.filter_by(username=username).first()

        if admin and check_password_hash(admin.password_hash, password):
            login_user(admin)
            next_page = request.args.get('next')
            flash('Logged in as admin successfully', 'success')
            return redirect(next_page or url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials', 'danger')
            return redirect(url_for('login'))
            
    return redirect(url_for('login'))

# Logout
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

#------------------------------Admin Routes------------------------------------------
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    # Get statistics for the dashboard
    total_lots = ParkingLot.query.count()
    total_spots = ParkingSpot.query.count()
    available_spots = ParkingSpot.query.filter_by(status='A').count()
    occupied_spots = ParkingSpot.query.filter_by(status='O').count()
    total_users = User.query.count()
    total_reservations = Reservation.query.count()

    # Calculate total amount earned
    total_earned = db.session.query(
        db.func.coalesce(db.func.sum(Reservation.parking_cost), 0)
    ).filter(Reservation.leaving_timestamp != None).scalar()
    
    return render_template(
        'admin/dashboard.html',
        total_lots=total_lots,
        total_spots=total_spots,
        available_spots=available_spots,
        occupied_spots=occupied_spots,
        total_users=total_users,
        total_reservations=total_reservations,
        total_earned=total_earned,
    )

@app.route('/admin/parking-lots')
@admin_required
def admin_parking_lots():

    parking_lots = ParkingLot.query.all()
    return render_template('admin/parking_lots.html', parking_lots=parking_lots)

@app.route('/admin/parking-lot/add', methods=['GET', 'POST'])
@admin_required
def add_parking_lot():
    if request.method == 'POST':
        location_name = request.form.get('location_name')
        price = request.form.get('price')
        address = request.form.get('address')
        pin_code = request.form.get('pin_code')
        number_of_spots = request.form.get('number_of_spots')
        
        # Validate form data
        if not all([location_name, price, address, pin_code, number_of_spots]):
            flash('All fields are required', 'danger')
            return render_template('admin/parking_lot_form.html')
            
        try:
            price = float(price)
            number_of_spots = int(number_of_spots)
            
            if price <= 0 or number_of_spots <= 0:
                flash('Price and number of spots must be positive', 'danger')
                return render_template('admin/parking_lot_form.html')
        except ValueError:
            flash('Price must be a number and number of spots must be an integer', 'danger')
            return render_template('admin/parking_lot_form.html')
            
        # Create new parking lot
        parking_lot = ParkingLot(
            location_name=location_name,
            price=price,
            address=address,
            pin_code=pin_code,
            number_of_spots=number_of_spots
        )
        
        try:
            db.session.add(parking_lot)
            db.session.commit()
            
            # Create parking spots for this lot
            for i in range(1, number_of_spots + 1):
                spot = ParkingSpot(lot_id=parking_lot.id, spot_number=i, status='A')
                db.session.add(spot)
            
            db.session.commit()
            flash('Parking lot created successfully', 'success')
            return redirect(url_for('admin_parking_lots'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creating parking lot: {str(e)}")
            flash('An error occurred while creating the parking lot', 'danger')
            
    return render_template('admin/parking_lot_form.html', lot=None)

@app.route('/admin/parking-lot/edit/<int:lot_id>', methods=['GET', 'POST'])
@admin_required
def edit_parking_lot(lot_id):
    parking_lot = ParkingLot.query.get_or_404(lot_id)
    
    if request.method == 'POST':
        location_name = request.form.get('location_name')
        price = request.form.get('price')
        address = request.form.get('address')
        pin_code = request.form.get('pin_code')
        number_of_spots = request.form.get('number_of_spots')
        
        # Validate form data
        if not all([location_name, price, address, pin_code, number_of_spots]):
            flash('All fields are required', 'danger')
            return render_template('admin/parking_lot_form.html', lot=parking_lot)
            
        try:
            price = float(price)
            new_number_of_spots = int(number_of_spots)
            
            if price <= 0 or new_number_of_spots <= 0:
                flash('Price and number of spots must be positive', 'danger')
                return render_template('admin/parking_lot_form.html', lot=parking_lot)
        except ValueError:
            flash('Price must be a number and number of spots must be an integer', 'danger')
            return render_template('admin/parking_lot_form.html', lot=parking_lot)
            
        # Update parking lot
        parking_lot.location_name = location_name
        parking_lot.price = price
        parking_lot.address = address
        parking_lot.pin_code = pin_code
        
        # Handle changes in number of spots
        current_spots_count = len(parking_lot.spots)
        
        try:
            # If spots are reduced, check if we can remove them (only remove empty spots)
            if new_number_of_spots < current_spots_count:
                # Get list of all empty spots
                empty_spots = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').all()
                
                # Check if there are enough empty spots to remove
                if len(empty_spots) < (current_spots_count - new_number_of_spots):
                    flash('Cannot reduce the number of spots: not enough empty spots', 'danger')
                    return render_template('admin/parking_lot_form.html', lot=parking_lot)
                
                # Remove excess empty spots
                spots_to_remove = empty_spots[:current_spots_count - new_number_of_spots]
                for spot in spots_to_remove:
                    db.session.delete(spot)
            
            # If spots are added, create new ones
            elif new_number_of_spots > current_spots_count:
                # Find the highest spot number
                max_spot = db.session.query(func.max(ParkingSpot.spot_number)).filter_by(lot_id=lot_id).scalar() or 0
                
                # Create new spots starting from the next number
                for i in range(max_spot + 1, max_spot + 1 + (new_number_of_spots - current_spots_count)):
                    spot = ParkingSpot(lot_id=lot_id, spot_number=i, status='A')
                    db.session.add(spot)
            
            parking_lot.number_of_spots = new_number_of_spots
            db.session.commit()
            flash('Parking lot updated successfully', 'success')
            return redirect(url_for('admin_parking_lots'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating parking lot: {str(e)}")
            flash('An error occurred while updating the parking lot', 'danger')
            
    return render_template('admin/parking_lot_form.html', lot=parking_lot)

@app.route('/admin/parking-lot/delete/<int:lot_id>', methods=['POST'])
@admin_required
def delete_parking_lot(lot_id):
    parking_lot = ParkingLot.query.get_or_404(lot_id)
    
    # Check if all spots are empty
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot_id, status='O').count()
    
    if occupied_spots > 0:
        flash('Cannot delete parking lot with occupied spots', 'danger')
        return redirect(url_for('admin_parking_lots'))
    
    try:
        # Delete the parking lot (cascade will delete associated spots)
        db.session.delete(parking_lot)
        db.session.commit()
        flash('Parking lot deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting parking lot: {str(e)}")
        flash('An error occurred while deleting the parking lot', 'danger')
        
    return redirect(url_for('admin_parking_lots'))

@app.route('/admin/parking-spots/<int:lot_id>')
@admin_required
def admin_parking_spots(lot_id):
    parking_lot = ParkingLot.query.get_or_404(lot_id)
    parking_spots = ParkingSpot.query.filter_by(lot_id=lot_id).order_by(ParkingSpot.spot_number).all()
    
    # Get current reservations for occupied spots
    spot_data = []
    for spot in parking_spots:
        data = {
            'spot': spot,
            'reservation': None,
            'user': None
        }
        
        if spot.status == 'O':
            reservation = spot.get_current_reservation()
            if reservation:
                data['reservation'] = reservation
                data['user'] = User.query.get(reservation.user_id)
        
        spot_data.append(data)

    now = get_current_time()

    return render_template('admin/parking_spots.html', 
                            parking_lot=parking_lot, 
                            spot_data=spot_data,
                            now=now,
                            calculate_duration=app.jinja_env.filters['calculate_duration'])


@app.route('/admin/users')
@admin_required
def admin_users():

    users = User.query.all()
    user_data = []
    
    for user in users:
        # Get active reservations count
        active_reservations = Reservation.query.join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)\
            .filter(Reservation.user_id == user.id, Reservation.leaving_timestamp == None).count()
        
        # Get total reservations count
        total_reservations = Reservation.query.filter_by(user_id=user.id).count()

        # Calculate total cost for completed reservations
        total_cost = db.session.query(db.func.coalesce(db.func.sum(Reservation.parking_cost), 0))\
            .filter(Reservation.user_id == user.id, Reservation.leaving_timestamp != None).scalar()
        
        user_data.append({
            'user': user,
            'active_reservations': active_reservations,
            'total_reservations': total_reservations,
            'total_cost' : total_cost
        })
    
    now = get_current_time()
        
    return render_template('admin/users.html', 
                            user_data=user_data,
                            now=now,
                            calculate_duration=app.jinja_env.filters['calculate_duration'])

@app.route('/admin/user/block/<int:user_id>', methods=['POST'])
@admin_required
def block_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # Check if user has active reservations
    active_reservations = Reservation.query.join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)\
        .filter(Reservation.user_id == user.id, Reservation.leaving_timestamp == None).count()
    
    if active_reservations > 0:
        flash('Cannot block a user with active reservations', 'danger')
        return redirect(url_for('admin_users'))
    
    try:
        # Toggle the blocked status
        user.is_blocked = not user.is_blocked
        db.session.commit()
        
        status = "blocked" if user.is_blocked else "unblocked"
        flash(f'User {user.username} has been {status} successfully', 'success')
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error blocking/unblocking user: {str(e)}")
        flash('An error occurred while updating user status', 'danger')
        
    return redirect(url_for('admin_users'))

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # Check if user has active reservations
    active_reservations = Reservation.query.join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)\
        .filter(Reservation.user_id == user.id, Reservation.leaving_timestamp == None).count()
    
    if active_reservations > 0:
        flash('Cannot delete a user with active reservations', 'danger')
        return redirect(url_for('admin_users'))
    
    try:
        # Delete the user (cascade will delete their reservations)
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.username} has been deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting user: {str(e)}")
        flash('An error occurred while deleting the user', 'danger')
        
    return redirect(url_for('admin_users'))

# API Routes for Chart Data
# It includes lots occupancy and reservations by day for the last 7 days
@app.route('/api/admin/chart-data')
@admin_required
def admin_chart_data():
    # Get data for lots occupancy
    parking_lots = ParkingLot.query.all()
    lots_data = {
        'labels': [lot.location_name for lot in parking_lots],
        'available': [lot.get_available_spots_count() for lot in parking_lots],
        'occupied': [lot.get_occupied_spots_count() for lot in parking_lots]
    }
    
    # Get data for reservations by day (last 7 days)
    days = 7
    today = get_current_time().date()
    dates = [(today - timedelta(days=i)) for i in range(days)]
    dates.reverse()  # Oldest to newest
    
    reservations_count = []
    for date in dates:
        start_dt = datetime.combine(date, datetime.min.time())  # naive
        end_dt = datetime.combine(date + timedelta(days=1), datetime.min.time())  # naive
        count = Reservation.query.filter(
            Reservation.parking_timestamp >= start_dt,
            Reservation.parking_timestamp < end_dt
        ).count()
        reservations_count.append(count)
    
    reservations_data = {
        'labels': [date.strftime('%Y-%m-%d') for date in dates],
        'counts': reservations_count
    }
    
    return jsonify({
        'lots': lots_data,
        'reservations': reservations_data
    })

#parking spots chart data for admin 
@app.route('/api/admin/parking-spots/<int:lot_id>')
@admin_required
def api_admin_parking_spots(lot_id):
    parking_spots = ParkingSpot.query.filter_by(lot_id=lot_id).order_by(ParkingSpot.spot_number).all()
    spot_data = []
    for spot in parking_spots:
        spot_dict = {
            'id': spot.id,
            'spot_number': spot.spot_number,
            'status': spot.status,
        }
        reservation_dict = None
        user_dict = None
        if spot.status == 'O':
            reservation = spot.get_current_reservation()
            if reservation:
                reservation_dict = {
                    'id': reservation.id,
                    'parking_timestamp': reservation.parking_timestamp.isoformat() if reservation.parking_timestamp else None,
                    'leaving_timestamp': reservation.leaving_timestamp.isoformat() if reservation.leaving_timestamp else None,
                }
                user = User.query.get(reservation.user_id)
                if user:
                    user_dict = {
                        'id': user.id,
                        'username': user.username,
                    }
        spot_data.append({
            'spot': spot_dict,
            'reservation': reservation_dict,
            'user': user_dict
        })
    return jsonify(spot_data)


#------------------------------User Routes------------------------------------------
@app.route('/user/dashboard')
@login_required
def user_dashboard():
    if current_user.get_id().startswith('admin_'):
        return redirect(url_for('admin_dashboard'))
    
    # Get active reservation if exists
    active_reservation = Reservation.query.join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)\
        .filter(Reservation.user_id == current_user.id, Reservation.leaving_timestamp == None).first()
    
    active_spot = None
    parking_lot = None
    
    if active_reservation:
        active_spot = ParkingSpot.query.get(active_reservation.spot_id)
        parking_lot = ParkingLot.query.get(active_spot.lot_id)
    
    # Get statistics for charts
    completed_reservations = Reservation.query.filter(
        Reservation.user_id == current_user.id, 
        Reservation.leaving_timestamp != None
    ).order_by(Reservation.parking_timestamp.desc()).limit(5).all()

    # Prepare data for the parking history chart for user dashboard
    if completed_reservations:
        chart_data = {
            'labels': [f"Res #{r.id}" for r in completed_reservations],
            'durations': [round((r.leaving_timestamp - r.parking_timestamp).total_seconds() / 3600, 2) for r in completed_reservations],
            'costs': [round(r.parking_cost, 2) for r in completed_reservations]
        }
    else:
        chart_data = {'labels': [], 'durations': [], 'costs': []}
    
    # Get all available parking lots
    parking_lots = ParkingLot.query.all()
    
    now = get_current_time()
    
    return render_template(
        'user/dashboard.html', 
        active_reservation=active_reservation,
        active_spot=active_spot,
        parking_lot=parking_lot,
        parking_lots=parking_lots,
        chart_data=chart_data,
        now=now,
        calculate_duration=app.jinja_env.filters['calculate_duration']
    )

@app.route('/user/parking-lots')
@login_required
def user_parking_lots():
    if current_user.get_id().startswith('admin_'):
        return redirect(url_for('admin_dashboard'))
    
    # Check if user already has an active reservation
    active_reservation = Reservation.query.join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)\
        .filter(Reservation.user_id == current_user.id, Reservation.leaving_timestamp == None).first()
    
    if active_reservation:
        flash('You already have an active reservation. You cannot book another spot.', 'info')
        return redirect(url_for('user_dashboard'))
    
    parking_lots = ParkingLot.query.all()
    lot_data = []
    
    for lot in parking_lots:
        # Get number of available spots
        available_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').count()
        
        lot_data.append({
            'lot': lot,
            'available_spots': available_spots
        })
        
    return render_template('user/parking_lots.html', lot_data=lot_data)

@app.route('/user/book-spot/<int:lot_id>', methods=['POST'])
@login_required
def book_spot(lot_id):
    if current_user.get_id().startswith('admin_'):
        return redirect(url_for('admin_dashboard'))
    
    # Check if user already has an active reservation
    active_reservation = Reservation.query.join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)\
        .filter(Reservation.user_id == current_user.id, Reservation.leaving_timestamp == None).first()
    
    if active_reservation:
        flash('You already have an active reservation. You cannot book another spot.', 'warning')
        return redirect(url_for('user_dashboard'))
    
    # Find the first available spot in the lot
    available_spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').first()
    
    if not available_spot:
        flash('No available spots in this parking lot', 'danger')
        return redirect(url_for('user_parking_lots'))
    
    try:
        # Mark the spot as occupied
        available_spot.status = 'O'
        
        # Create a new reservation
        reservation = Reservation(
            user_id=current_user.id,
            spot_id=available_spot.id,
            parking_timestamp=get_current_time(),
        )
        
        db.session.add(reservation)
        db.session.commit()
        
        flash('Spot booked successfully', 'success')
        return redirect(url_for('user_dashboard'))
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error booking spot: {str(e)}")
        flash('An error occurred while booking the spot', 'danger')
        return redirect(url_for('user_parking_lots'))

@app.route('/user/release-spot/<int:reservation_id>', methods=['POST'])
@login_required
def release_spot(reservation_id):
    if current_user.get_id().startswith('admin_'):
        return redirect(url_for('admin_dashboard'))
    
    # Get the reservation
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # Verify the reservation belongs to the current user
    if reservation.user_id != current_user.id:
        flash('Unauthorized action', 'danger')
        return redirect(url_for('user_dashboard'))
    
    # Verify the reservation is active
    if reservation.leaving_timestamp is not None:
        flash('This reservation is already completed', 'warning')
        return redirect(url_for('user_dashboard'))
    
    try:
        # Set the leaving timestamp
        reservation.leaving_timestamp = get_current_time()
        
        # Calculate the parking cost
        reservation.parking_cost = reservation.calculate_cost()
        
        # Mark the spot as available
        spot = ParkingSpot.query.get(reservation.spot_id)
        spot.status = 'A'
        
        db.session.commit()
        
        flash('Spot released successfully', 'success')
        return redirect(url_for('user_dashboard'))
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error releasing spot: {str(e)}")
        flash('An error occurred while releasing the spot', 'danger')
        return redirect(url_for('user_dashboard'))

@app.route('/user/history')
@login_required
def user_history():
    if current_user.get_id().startswith('admin_'):
        return redirect(url_for('admin_dashboard'))
    
    # Get all user reservations
    reservations = Reservation.query.filter_by(user_id=current_user.id).order_by(Reservation.parking_timestamp.desc()).all()
    
    reservation_data = []
    total_spent = 0
    
    for res in reservations:
        spot = ParkingSpot.query.get(res.spot_id)
        lot = ParkingLot.query.get(spot.lot_id)
        
        # Calculate duration and cost
        duration = None
        cost = 0
        
        if res.leaving_timestamp:
            duration = res.leaving_timestamp - res.parking_timestamp
            duration_hours = duration.total_seconds() / 3600
            cost = res.parking_cost
            total_spent += cost
        
        reservation_data.append({
            'reservation': res,
            'spot': spot,
            'lot': lot,
            'duration': duration,
            'cost': cost
        })
        
    return render_template('user/history.html', 
                            reservation_data=reservation_data, 
                            total_spent=total_spent,
                            calculate_duration=app.jinja_env.filters['calculate_duration'])



@app.route('/api/user/chart-data')
@login_required
def user_chart_data():
    
    # Get all completed reservations for the user
    completed_reservations = Reservation.query.filter(
        Reservation.user_id == current_user.id, 
        Reservation.leaving_timestamp != None
    ).order_by(Reservation.parking_timestamp.desc()).all()

    # Prepare data for the parking history chart
    history_data = {
        'labels': [res.parking_timestamp.strftime('%Y-%m-%d') for res in completed_reservations],
        'durations': [round((res.leaving_timestamp - res.parking_timestamp).total_seconds() / 3600, 2) for res in completed_reservations],
        'costs': [round(res.parking_cost, 2) for res in completed_reservations]
    }
    
    return jsonify({
        'history': history_data
    })
