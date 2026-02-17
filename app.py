"""
Hospital Management System
A comprehensive Flask-based hospital management application
"""


from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import io
import random
import string
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer

app = Flask(__name__)
app.config['SECRET_KEY'] = 'hospital-management-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ==================== MODELS ====================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, doctor, receptionist
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    address = db.Column(db.Text)
    contact = db.Column(db.String(20))
    blood_group = db.Column(db.String(10))
    disease = db.Column(db.Text)
    photo = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    bills = db.relationship('Bill', backref='patient', lazy=True)

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100))
    qualification = db.Column(db.String(100))
    experience = db.Column(db.Integer)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    salary = db.Column(db.Float)
    availability = db.Column(db.String(50), default='Available')
    photo = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    appointments = db.relationship('Appointment', backref='doctor', lazy=True)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.String(20))
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default='Scheduled')  # Scheduled, Completed, Cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Bill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'))
    total_amount = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    gst = db.Column(db.Float, default=0)
    final_amount = db.Column(db.Float, default=0)
    services = db.Column(db.Text)  # JSON string of services
    medicines = db.Column(db.Text)  # JSON string of medicines
    room_charges = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='Pending')  # Pending, Paid
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Medicine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    medicine_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    company = db.Column(db.String(100))
    category = db.Column(db.String(50))
    price = db.Column(db.Float)
    quantity = db.Column(db.Integer, default=0)
    expiry_date = db.Column(db.Date)
    min_stock = db.Column(db.Integer, default=10)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class LabTest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.String(20), unique=True, nullable=False)
    test_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))
    charges = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class LabReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey('lab_test.id'), nullable=False)
    result = db.Column(db.Text)
    status = db.Column(db.String(20), default='Pending')  # Pending, Completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Relationships
    patient = db.relationship('Patient', backref=db.backref('lab_reports', lazy=True))
    test = db.relationship('LabTest', backref=db.backref('lab_reports', lazy=True))

class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    room_number = db.Column(db.String(20), unique=True, nullable=False)
    room_type = db.Column(db.String(50))  # General, ICU, Private
    charges = db.Column(db.Float)
    status = db.Column(db.String(20), default='Available')  # Available, Occupied
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Staff(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50))  # Nurse, Admin Staff, Technician
    phone = db.Column(db.String(20))
    salary = db.Column(db.Float)
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Discharge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    discharge_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    bill_id = db.Column(db.Integer, db.ForeignKey('bill.id'))
    discharge_date = db.Column(db.DateTime, default=datetime.utcnow)
    summary = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Relationship
    patient = db.relationship('Patient', backref=db.backref('discharges', lazy=True))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== HELPER FUNCTIONS ====================

def generate_id(prefix):
    """Generate unique ID with prefix"""
    random_num = ''.join(random.choices(string.digits, k=6))
    return f"{prefix}{random_num}"

def calculate_gst(amount, rate=18):
    """Calculate GST"""
    return (amount * rate) / 100

# ==================== ROUTES ====================

# Home & Authentication
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        name = request.form.get('name')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        user = User(username=username, password=hashed_password, role=role, name=name)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        new_password = request.form.get('new_password')
        user = User.query.filter_by(username=username).first()
        
        if user:
            user.password = generate_password_hash(new_password)
            db.session.commit()
            flash('Password reset successful! Please login with new password.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Username not found', 'danger')
    return render_template('forgot_password.html')

# Dashboard
@app.route('/dashboard')
@login_required
def dashboard():
    today = datetime.now().date()
    
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    today_appointments = Appointment.query.filter_by(date=today).count()
    today_admissions = Patient.query.filter(db.func.date(Patient.created_at) == today).count()
    
    # Calculate total revenue (paid bills)
    total_revenue = db.session.query(db.func.sum(Bill.final_amount)).filter_by(status='Paid').scalar() or 0
    
    stats = {
        'total_patients': total_patients,
        'total_doctors': total_doctors,
        'today_appointments': today_appointments,
        'today_admissions': today_admissions,
        'total_revenue': total_revenue
    }
    
    return render_template('dashboard.html', stats=stats, datetime=datetime)

# Patient Management
@app.route('/patients')
@login_required
def patients():
    search = request.args.get('search', '')
    if search:
        patients_list = Patient.query.filter(
            db.or_(
                Patient.name.like(f'%{search}%'),
                Patient.patient_id.like(f'%{search}%'),
                Patient.contact.like(f'%{search}%')
            )
        ).all()
    else:
        patients_list = Patient.query.all()
    return render_template('patients.html', patients=patients_list)

@app.route('/patients/add', methods=['GET', 'POST'])
@login_required
def add_patient():
    if request.method == 'POST':
        patient_id = generate_id('PAT')
        age = request.form.get('age')
        patient = Patient(
            patient_id=patient_id,
            name=request.form.get('name'),
            age=int(age) if age else None,
            gender=request.form.get('gender'),
            address=request.form.get('address'),
            contact=request.form.get('contact'),
            blood_group=request.form.get('blood_group'),
            disease=request.form.get('disease')
        )
        db.session.add(patient)
        db.session.commit()
        flash('Patient added successfully!', 'success')
        return redirect(url_for('patients'))
    return render_template('add_patient.html')

@app.route('/patients/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_patient(id):
    patient = Patient.query.get_or_404(id)
    if request.method == 'POST':
        age = request.form.get('age')
        patient.name = request.form.get('name')
        patient.age = int(age) if age else None
        patient.gender = request.form.get('gender')
        patient.address = request.form.get('address')
        patient.contact = request.form.get('contact')
        patient.blood_group = request.form.get('blood_group')
        patient.disease = request.form.get('disease')
        db.session.commit()
        flash('Patient updated successfully!', 'success')
        return redirect(url_for('patients'))
    return render_template('edit_patient.html', patient=patient)

@app.route('/patients/delete/<int:id>')
@login_required
def delete_patient(id):
    patient = Patient.query.get_or_404(id)
    db.session.delete(patient)
    db.session.commit()
    flash('Patient deleted successfully!', 'success')
    return redirect(url_for('patients'))

@app.route('/patients/<int:id>')
@login_required
def patient_details(id):
    patient = Patient.query.get_or_404(id)
    appointments = Appointment.query.filter_by(patient_id=id).all()
    bills = Bill.query.filter_by(patient_id=id).all()
    return render_template('patient_details.html', patient=patient, appointments=appointments, bills=bills)

# Doctor Management
@app.route('/doctors')
@login_required
def doctors():
    doctors_list = Doctor.query.all()
    return render_template('doctors.html', doctors=doctors_list)

@app.route('/doctors/add', methods=['GET', 'POST'])
@login_required
def add_doctor():
    if request.method == 'POST':
        doctor_id = generate_id('DOC')
        doctor = Doctor(
            doctor_id=doctor_id,
            name=request.form.get('name'),
            specialization=request.form.get('specialization'),
            qualification=request.form.get('qualification'),
            experience=request.form.get('experience'),
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            salary=request.form.get('salary'),
            availability=request.form.get('availability')
        )
        db.session.add(doctor)
        db.session.commit()
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('doctors'))
    return render_template('add_doctor.html')

@app.route('/doctors/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_doctor(id):
    doctor = Doctor.query.get_or_404(id)
    if request.method == 'POST':
        doctor.name = request.form.get('name')
        doctor.specialization = request.form.get('specialization')
        doctor.qualification = request.form.get('qualification')
        doctor.experience = request.form.get('experience')
        doctor.phone = request.form.get('phone')
        doctor.email = request.form.get('email')
        doctor.salary = request.form.get('salary')
        doctor.availability = request.form.get('availability')
        db.session.commit()
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('doctors'))
    return render_template('edit_doctor.html', doctor=doctor)

@app.route('/doctors/delete/<int:id>')
@login_required
def delete_doctor(id):
    doctor = Doctor.query.get_or_404(id)
    db.session.delete(doctor)
    db.session.commit()
    flash('Doctor deleted successfully!', 'success')
    return redirect(url_for('doctors'))

# Appointment Management
@app.route('/appointments')
@login_required
def appointments():
    doctor_filter = request.args.get('doctor')
    date_filter = request.args.get('date')
    
    query = Appointment.query
    if doctor_filter:
        query = query.filter_by(doctor_id=doctor_filter)
    if date_filter:
        query = query.filter_by(date=date_filter)
    
    appointments_list = query.order_by(Appointment.date.desc()).all()
    doctors = Doctor.query.all()
    return render_template('appointments.html', appointments=appointments_list, doctors=doctors)

@app.route('/appointments/add', methods=['GET', 'POST'])
@login_required
def add_appointment():
    if request.method == 'POST':
        appointment_id = generate_id('APT')
        appointment = Appointment(
            appointment_id=appointment_id,
            patient_id=request.form.get('patient_id'),
            doctor_id=request.form.get('doctor_id'),
            date=datetime.strptime(request.form.get('date'), '%Y-%m-%d').date(),
            time=request.form.get('time'),
            reason=request.form.get('reason')
        )
        db.session.add(appointment)
        db.session.commit()
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('appointments'))
    
    patients = Patient.query.all()
    doctors = Doctor.query.all()
    return render_template('add_appointment.html', patients=patients, doctors=doctors)

@app.route('/appointments/cancel/<int:id>')
@login_required
def cancel_appointment(id):
    appointment = Appointment.query.get_or_404(id)
    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled!', 'success')
    return redirect(url_for('appointments'))

@app.route('/appointments/reschedule/<int:id>', methods=['GET', 'POST'])
@login_required
def reschedule_appointment(id):
    appointment = Appointment.query.get_or_404(id)
    if request.method == 'POST':
        appointment.date = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date()
        appointment.time = request.form.get('time')
        db.session.commit()
        flash('Appointment rescheduled!', 'success')
        return redirect(url_for('appointments'))
    return render_template('reschedule_appointment.html', appointment=appointment)

# Billing Management
@app.route('/bills')
@login_required
def bills():
    bills_list = Bill.query.order_by(Bill.created_at.desc()).all()
    return render_template('bills.html', bills=bills_list)

@app.route('/bills/add', methods=['GET', 'POST'])
@login_required
def add_bill():
    if request.method == 'POST':
        bill_number = generate_id('BILL')
        patient_id = request.form.get('patient_id')
        services = request.form.get('services')
        medicines = request.form.get('medicines')
        room_charges = request.form.get('room_charges') or 0
        discount = request.form.get('discount') or 0
        
        # Calculate total
        service_total = float(request.form.get('service_total', 0))
        medicine_total = float(request.form.get('medicine_total', 0))
        total = service_total + medicine_total + float(room_charges)
        
        # Calculate GST
        gst = calculate_gst(total - float(discount))
        
        # Final amount
        final_amount = total - float(discount) + gst
        
        bill = Bill(
            bill_number=bill_number,
            patient_id=patient_id,
            services=services,
            medicines=medicines,
            room_charges=room_charges,
            discount=discount,
            gst=gst,
            total_amount=total,
            final_amount=final_amount
        )
        db.session.add(bill)
        db.session.commit()
        flash('Bill generated successfully!', 'success')
        return redirect(url_for('bills'))
    
    patients = Patient.query.all()
    medicines = Medicine.query.all()
    return render_template('add_bill.html', patients=patients, medicines=medicines)

@app.route('/bills/<int:id>')
@login_required
def bill_details(id):
    bill = Bill.query.get_or_404(id)
    return render_template('bill_details.html', bill=bill)

@app.route('/bills/pay/<int:id>')
@login_required
def pay_bill(id):
    bill = Bill.query.get_or_404(id)
    bill.status = 'Paid'
    db.session.commit()
    flash('Bill marked as paid!', 'success')
    return redirect(url_for('bills'))

@app.route('/bills/print/<int:id>')
@login_required
def print_bill(id):
    bill = Bill.query.get_or_404(id)
    patient = Patient.query.get(bill.patient_id)
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    
    elements = []
    
    # Title
    elements.append(Paragraph("HOSPITAL MANAGEMENT SYSTEM", styles['Title']))
    elements.append(Paragraph("Bill Receipt", styles['Heading2']))
    elements.append(Spacer(1, 20))
    
    # Bill Details
    data = [
        ['Bill Number:', bill.bill_number],
        ['Patient Name:', patient.name],
        ['Patient ID:', patient.patient_id],
        ['Date:', bill.created_at.strftime('%Y-%m-%d')],
        ['', ''],
        ['Service Charges:', f'₹{bill.total_amount - bill.room_charges - float(bill.medicines or 0)}'],
        ['Room Charges:', f'₹{bill.room_charges}'],
        ['Medicines:', f'₹{bill.medicines or 0}'],
        ['Discount:', f'₹{bill.discount}'],
        ['GST (18%):', f'₹{bill.gst}'],
        ['Total Amount:', f'₹{bill.final_amount}'],
    ]
    
    table = Table(data, colWidths=[2*inch, 2*inch])
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name=f'bill_{bill.bill_number}.pdf', mimetype='application/pdf')

# Pharmacy / Medicine Management
@app.route('/medicines')
@login_required
def medicines():
    medicines_list = Medicine.query.all()
    # Check for low stock
    low_stock = [m for m in medicines_list if m.quantity <= m.min_stock]
    return render_template('medicines.html', medicines=medicines_list, low_stock=low_stock)

@app.route('/medicines/add', methods=['GET', 'POST'])
@login_required
def add_medicine():
    if request.method == 'POST':
        medicine_id = generate_id('MED')
        expiry = request.form.get('expiry_date')
        expiry_date = datetime.strptime(expiry, '%Y-%m-%d').date() if expiry else None
        
        medicine = Medicine(
            medicine_id=medicine_id,
            name=request.form.get('name'),
            company=request.form.get('company'),
            category=request.form.get('category'),
            price=request.form.get('price'),
            quantity=request.form.get('quantity'),
            expiry_date=expiry_date,
            min_stock=request.form.get('min_stock')
        )
        db.session.add(medicine)
        db.session.commit()
        flash('Medicine added successfully!', 'success')
        return redirect(url_for('medicines'))
    return render_template('add_medicine.html')

@app.route('/medicines/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_medicine(id):
    medicine = Medicine.query.get_or_404(id)
    if request.method == 'POST':
        medicine.name = request.form.get('name')
        medicine.company = request.form.get('company')
        medicine.category = request.form.get('category')
        medicine.price = request.form.get('price')
        medicine.quantity = request.form.get('quantity')
        medicine.min_stock = request.form.get('min_stock')
        
        expiry = request.form.get('expiry_date')
        if expiry:
            medicine.expiry_date = datetime.strptime(expiry, '%Y-%m-%d').date()
        
        db.session.commit()
        flash('Medicine updated successfully!', 'success')
        return redirect(url_for('medicines'))
    return render_template('edit_medicine.html', medicine=medicine)

@app.route('/medicines/delete/<int:id>')
@login_required
def delete_medicine(id):
    medicine = Medicine.query.get_or_404(id)
    db.session.delete(medicine)
    db.session.commit()
    flash('Medicine deleted successfully!', 'success')
    return redirect(url_for('medicines'))

# Laboratory Management
@app.route('/lab_tests')
@login_required
def lab_tests():
    tests = LabTest.query.all()
    return render_template('lab_tests.html', tests=tests)

@app.route('/lab_tests/add', methods=['GET', 'POST'])
@login_required
def add_lab_test():
    if request.method == 'POST':
        test_id = generate_id('TEST')
        test = LabTest(
            test_id=test_id,
            test_name=request.form.get('test_name'),
            category=request.form.get('category'),
            charges=request.form.get('charges')
        )
        db.session.add(test)
        db.session.commit()
        flash('Lab test added successfully!', 'success')
        return redirect(url_for('lab_tests'))
    return render_template('add_lab_test.html')

@app.route('/lab_tests/delete/<int:id>')
@login_required
def delete_lab_test(id):
    test = LabTest.query.get_or_404(id)
    db.session.delete(test)
    db.session.commit()
    flash('Lab test deleted successfully!', 'success')
    return redirect(url_for('lab_tests'))

@app.route('/lab_reports')
@login_required
def lab_reports():
    reports = LabReport.query.all()
    return render_template('lab_reports.html', reports=reports)

@app.route('/lab_reports/add', methods=['GET', 'POST'])
@login_required
def add_lab_report():
    if request.method == 'POST':
        report_id = generate_id('RPT')
        report = LabReport(
            report_id=report_id,
            patient_id=request.form.get('patient_id'),
            test_id=request.form.get('test_id'),
            result=request.form.get('result'),
            status=request.form.get('status')
        )
        db.session.add(report)
        db.session.commit()
        flash('Lab report added successfully!', 'success')
        return redirect(url_for('lab_reports'))
    
    patients = Patient.query.all()
    tests = LabTest.query.all()
    return render_template('add_lab_report.html', patients=patients, tests=tests)

# Room Management
@app.route('/rooms')
@login_required
def rooms():
    rooms_list = Room.query.all()
    return render_template('rooms.html', rooms=rooms_list)

@app.route('/rooms/add', methods=['GET', 'POST'])
@login_required
def add_room():
    if request.method == 'POST':
        room = Room(
            room_number=request.form.get('room_number'),
            room_type=request.form.get('room_type'),
            charges=request.form.get('charges')
        )
        db.session.add(room)
        db.session.commit()
        flash('Room added successfully!', 'success')
        return redirect(url_for('rooms'))
    return render_template('add_room.html')

@app.route('/rooms/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_room(id):
    room = Room.query.get_or_404(id)
    if request.method == 'POST':
        room.room_number = request.form.get('room_number')
        room.room_type = request.form.get('room_type')
        room.charges = request.form.get('charges')
        room.status = request.form.get('status')
        db.session.commit()
        flash('Room updated successfully!', 'success')
        return redirect(url_for('rooms'))
    return render_template('edit_room.html', room=room)

@app.route('/rooms/delete/<int:id>')
@login_required
def delete_room(id):
    room = Room.query.get_or_404(id)
    db.session.delete(room)
    db.session.commit()
    flash('Room deleted successfully!', 'success')
    return redirect(url_for('rooms'))

@app.route('/rooms/assign/<int:id>', methods=['GET', 'POST'])
@login_required
def assign_room(id):
    room = Room.query.get_or_404(id)
    if request.method == 'POST':
        room.patient_id = request.form.get('patient_id')
        room.status = 'Occupied'
        db.session.commit()
        flash('Room assigned successfully!', 'success')
        return redirect(url_for('rooms'))
    
    patients = Patient.query.all()
    return render_template('assign_room.html', room=room, patients=patients)

# Staff Management
@app.route('/staff')
@login_required
def staff():
    staff_list = Staff.query.all()
    return render_template('staff.html', staff=staff_list)

@app.route('/staff/add', methods=['GET', 'POST'])
@login_required
def add_staff():
    if request.method == 'POST':
        staff_id = generate_id('STF')
        staff = Staff(
            staff_id=staff_id,
            name=request.form.get('name'),
            role=request.form.get('role'),
            phone=request.form.get('phone'),
            salary=request.form.get('salary'),
            address=request.form.get('address')
        )
        db.session.add(staff)
        db.session.commit()
        flash('Staff added successfully!', 'success')
        return redirect(url_for('staff'))
    return render_template('add_staff.html')

@app.route('/staff/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_staff(id):
    staff = Staff.query.get_or_404(id)
    if request.method == 'POST':
        staff.name = request.form.get('name')
        staff.role = request.form.get('role')
        staff.phone = request.form.get('phone')
        staff.salary = request.form.get('salary')
        staff.address = request.form.get('address')
        db.session.commit()
        flash('Staff updated successfully!', 'success')
        return redirect(url_for('staff'))
    return render_template('edit_staff.html', staff=staff)

@app.route('/staff/delete/<int:id>')
@login_required
def delete_staff(id):
    staff = Staff.query.get_or_404(id)
    db.session.delete(staff)
    db.session.commit()
    flash('Staff deleted successfully!', 'success')
    return redirect(url_for('staff'))

# Reports
@app.route('/reports')
@login_required
def reports():
    return render_template('reports.html')

@app.route('/reports/daily')
@login_required
def daily_report():
    today = datetime.now().date()
    
    # Daily appointments
    appointments = Appointment.query.filter_by(date=today).all()
    
    # Daily revenue
    daily_bills = Bill.query.filter(
        db.func.date(Bill.created_at) == today,
        Bill.status == 'Paid'
    ).all()
    daily_revenue = sum(b.final_amount for b in daily_bills)
    
    # Daily patients
    daily_patients = Patient.query.filter(
        db.func.date(Patient.created_at) == today
    ).count()
    
    data = {
        'date': today,
        'appointments': appointments,
        'revenue': daily_revenue,
        'patients': daily_patients,
        'bills': daily_bills
    }
    
    return render_template('daily_report.html', data=data)

@app.route('/reports/monthly')
@login_required
def monthly_report():
    today = datetime.now()
    first_day = today.replace(day=1)
    
    # Monthly appointments
    appointments = Appointment.query.filter(
        Appointment.date >= first_day.date()
    ).all()
    
    # Monthly revenue
    monthly_bills = Bill.query.filter(
        Bill.created_at >= first_day,
        Bill.status == 'Paid'
    ).all()
    monthly_revenue = sum(b.final_amount for b in monthly_bills)
    
    # Monthly patients
    monthly_patients = Patient.query.filter(
        Patient.created_at >= first_day
    ).count()
    
    data = {
        'month': today.strftime('%B %Y'),
        'appointments': appointments,
        'revenue': monthly_revenue,
        'patients': monthly_patients,
        'bills': monthly_bills
    }
    
    return render_template('monthly_report.html', data=data)

# Discharge Management
@app.route('/discharge')
@login_required
def discharge():
    discharges = Discharge.query.all()
    return render_template('discharge.html', discharges=discharges)

@app.route('/discharge/add', methods=['GET', 'POST'])
@login_required
def add_discharge():
    if request.method == 'POST':
        discharge_id = generate_id('DSC')
        discharge = Discharge(
            discharge_id=discharge_id,
            patient_id=request.form.get('patient_id'),
            bill_id=request.form.get('bill_id'),
            summary=request.form.get('summary')
        )
        
        # Free up the room if assigned
        patient = Patient.query.get(request.form.get('patient_id'))
        room = Room.query.filter_by(patient_id=patient.id).first()
        if room:
            room.patient_id = None
            room.status = 'Available'
        
        db.session.add(discharge)
        db.session.commit()
        flash('Patient discharged successfully!', 'success')
        return redirect(url_for('discharge'))
    
    patients = Patient.query.all()
    bills = Bill.query.filter_by(status='Paid').all()
    return render_template('add_discharge.html', patients=patients, bills=bills)

# Initialize Database
def init_db():
    with app.app_context():
        db.create_all()
        
        # Create default admin user if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                password=generate_password_hash('admin123'),
                role='admin',
                name='Administrator'
            )
            db.session.add(admin)
            
            # Create sample doctors
            doctors = [
                Doctor(doctor_id='DOC000001', name='Dr. Smith', specialization='Cardiology', qualification='MD', experience=10, phone='1234567890', email='smith@hospital.com', salary=50000),
                Doctor(doctor_id='DOC000002', name='Dr. Johnson', specialization='Neurology', qualification='MD, DM', experience=15, phone='1234567891', email='johnson@hospital.com', salary=60000),
                Doctor(doctor_id='DOC000003', name='Dr. Williams', specialization='Pediatrics', qualification='MD', experience=8, phone='1234567892', email='williams@hospital.com', salary=45000),
            ]
            for doctor in doctors:
                db.session.add(doctor)
            
            # Create sample rooms
            rooms = [
                Room(room_number='101', room_type='General', charges=500),
                Room(room_number='102', room_type='General', charges=500),
                Room(room_number='201', room_type='Private', charges=1500),
                Room(room_number='202', room_type='Private', charges=1500),
                Room(room_number='ICU01', room_type='ICU', charges=3000),
                Room(room_number='ICU02', room_type='ICU', charges=3000),
            ]
            for room in rooms:
                db.session.add(room)
            
            # Create sample medicines
            medicines = [
                Medicine(medicine_id='MED000001', name='Paracetamol', company='Cipla', category='Pain Relief', price=20, quantity=100, min_stock=20),
                Medicine(medicine_id='MED000002', name='Amoxicillin', company='Abbott', category='Antibiotic', price=50, quantity=50, min_stock=10),
                Medicine(medicine_id='MED000003', name='Aspirin', company='Bayer', category='Pain Relief', price=15, quantity=80, min_stock=15),
            ]
            for medicine in medicines:
                db.session.add(medicine)
            
            # Create sample lab tests
            tests = [
                LabTest(test_id='TEST001', test_name='Blood Test', category='Hematology', charges=300),
                LabTest(test_id='TEST002', test_name='Urine Test', category='Pathology', charges=200),
                LabTest(test_id='TEST003', test_name='ECG', category='Cardiology', charges=500),
                LabTest(test_id='TEST004', test_name='X-Ray', category='Radiology', charges=400),
            ]
            for test in tests:
                db.session.add(test)
            
            db.session.commit()
            print("Database initialized with sample data!")

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
