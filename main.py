from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from extensions import db
import pdfkit
from models import User, Patient, Doctor, Room, Medicine, Transaction, MedicalRecord
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost:8080/rs'  # Pastikan port dan database benar
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your_secret_key_here'

db.init_app(app)

# Definisikan filter format_rupiah
def format_rupiah(amount):
    return f"Rp {amount:,.0f}".replace(',', '.')

# Daftarkan filter ke Jinja2
app.jinja_env.filters['format_rupiah'] = format_rupiah


# Route untuk Landing Page
@app.route('/')
def landing():
    return render_template('landing.html')

# Route untuk Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and user.password == password:  # Cek password
            session['user_id'] = user.id
            session['role'] = user.role
            flash('Login berhasil!', 'success')
            return redirect(url_for('index'))  # Ganti dengan halaman yang sesuai
        else:
            flash('Username atau password salah', 'error')

    return render_template('login.html')

# Route untuk Logout
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('role', None)
    flash('Anda telah logout', 'success')
    return redirect(url_for('login'))

# Route untuk Menambahkan Pengguna
@app.route('/add_user', methods=['GET', 'POST'])
def add_user():
    if request.method == 'POST':
        try:
            username = request.form['username']
            email = request.form['email']  # Ambil email dari form
            password = request.form['password']
            
            # Membuat instance baru dari User
            new_user = User(username=username, email=email, password=password)
            
            # Menambahkan user ke database
            db.session.add(new_user)
            db.session.commit()
            
            flash('User  berhasil ditambahkan!', 'success')
            return redirect(url_for('add_user'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('add_user'))
    
    return render_template('add_user.html')  # Pastikan Anda memiliki template add_user.html

# Route untuk Halaman Utama setelah Login
@app.route('/index')
def index():
    if 'user_id' not in session:
        flash('Anda harus login terlebih dahulu', 'error')
        return redirect(url_for('login'))
    return render_template('index.html')

# Route untuk Pasien
@app.route('/patients', methods=['GET', 'POST'])
def patients():
    if request.method == 'POST':
        try:
            name = request.form['name']
            gender = request.form['gender']
            birth_date = request.form['birth_date']
            address = request.form['address']
            phone = request.form['phone']
            
            # Membuat instance baru dari Patient
            new_patient = Patient(
                name=name,
                gender=gender,
                birth_date=birth_date,
                address=address,
                phone=phone
            )
            
            # Menambahkan pasien ke database
            db.session.add(new_patient)
            db.session.commit()
            
            flash('Pasien berhasil ditambahkan!', 'success')
            return redirect(url_for('patients'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('patients'))
    
    # Mengambil semua pasien dari database
    patients = Patient.query.all()
    return render_template('patients.html', patients=patients)

# Route untuk Dokter
@app.route('/doctors', methods=['GET', 'POST'])
def doctors():
    if request.method == 'POST':
        try:
            # Mengambil data dari form
            name = request.form['name']
            gender = request.form['gender']
            phone = request.form['phone']
            specialty = request.form['specialty']
            address = request.form['address']
            
            # Membuat instance baru dari Doctor
            new_doctor = Doctor(
                name=name,
                gender=gender,
                phone=phone,
                specialty=specialty,
                address=address
            )
            
            # Menambahkan dokter ke database
            db.session.add(new_doctor)
            db.session.commit()
            
            flash('Dokter berhasil ditambahkan!', 'success')
            return redirect(url_for('doctors'))
        except Exception as e:
            db.session.rollback()  # Rollback jika terjadi kesalahan
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('doctors'))
    
    # Mengambil semua dokter dari database
    doctors = Doctor.query.all()
    return render_template('doctors.html', doctors=doctors)

# Route untuk Ruangan
@app.route('/rooms', methods=['GET', 'POST'])
def rooms():
    from models import Room
    if request.method == 'POST':
        try:
            room_number = request.form['room_number']
            room_type = request.form['room_type']
            
            new_room = Room(
                room_number=room_number,  # Menyertakan room_number
                room_type=room_type
            )
            
            db.session.add(new_room)
            db.session.commit()
            
            flash('Ruangan berhasil ditambahkan', 'success')
            return redirect(url_for('rooms'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('rooms'))
            
    rooms = Room.query.all()
    return render_template('rooms.html', rooms=rooms)

# Route untuk Obat
@app.route('/medicines', methods=['GET', 'POST'])
def medicines():
    if request.method == 'POST':
        try:
            name = request.form['name']
            dosage = request.form['dosage']
            expiration_date = request.form['expiration_date']
            
            # Membuat instance baru dari Medicine
            new_medicine = Medicine(
                name=name,
                dosage=dosage,
                expiration_date=expiration_date
            )
            
            # Menambahkan obat ke database
            db.session.add(new_medicine)
            db.session.commit()
            
            flash('Obat berhasil ditambahkan!', 'success')
            return redirect(url_for('medicines'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('medicines'))
    
    # Mengambil semua obat dari database
    medicines = Medicine.query.all()
    return render_template('medicines.html', medicines=medicines)

# Pasien view medical records
@app.route('/view_medical_records', methods=['GET', 'POST'])
def view_medical_records():
    records = []
    if request.method == 'POST':
        patient_name = request.form['patient_name']
        doctor_name = request.form['doctor_name']
        
        # Mencari pasien berdasarkan nama
        patient = Patient.query.filter_by(name=patient_name).first()
        if patient:
            # Mencari rekam medis berdasarkan ID pasien dan nama dokter
            records = MedicalRecord.query.join(Doctor).filter(
                MedicalRecord.patient_id == patient.id,
                Doctor.name == doctor_name
            ).all()
            
            if not records:
                flash('Tidak ada rekam medis ditemukan untuk pasien dan dokter tersebut.', 'error')
        else:
            flash('Pasien tidak ditemukan!', 'error')
    
    # Mengambil informasi tambahan untuk setiap rekam medis
    detailed_records = []
    for record in records:
        doctor = Doctor.query.get(record.doctor_id)  # Ambil informasi dokter
        detailed_records.append({
            'id': record.id,
            'patient_name': patient.name,
            'patient_gender': patient.gender,  # Pastikan ada field gender di model Patient
            'patient_phone': patient.phone,  # Pastikan ada field phone di model Patient
            'doctor_name': doctor.name if doctor else None,
            'doctor_gender': doctor.gender if doctor else None,  # Pastikan ada field gender di model Doctor
            'disease': record.disease,
            'service_type': record.service_type
        })

    return render_template('view_medical_records.html', records=detailed_records)

# Route Database
# Route untuk Melihat Database
@app.route('/database')
def view_database():
    from models import Patient, Doctor, Room, Medicine, Transaction, MedicalRecord
    patients = Patient.query.all()
    doctors = Doctor.query.all()
    rooms = Room.query.all()
    medicines = Medicine.query.all()
    transactions = Transaction.query.all()
    medical_records = MedicalRecord.query.all()
    
    return render_template('database.html', 
                           patients=patients, 
                           doctors=doctors, 
                           rooms=rooms, 
                           medicines=medicines, 
                           transactions=transactions, 
                           medical_records=medical_records)

@app.route('/edit_doctor/<int:doctor_id>', methods=['GET', 'POST'])
def edit_doctor(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    if request.method == 'POST':
        try:
            doctor.name = request.form['name']
            doctor.gender = request.form['gender']
            doctor.phone = request.form['phone']
            doctor.specialty = request.form['specialty']
            doctor.address = request.form['address']
            db.session.commit()
            flash('Dokter berhasil diperbarui!', 'success')
            return redirect(url_for('view_database'))  # Redirect to view_database
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('view_database'))  # Redirect to view_database
    return render_template('edit_doctor.html', doctor=doctor)

@app.route('/delete_doctor/<int:doctor_id>', methods=['POST'])
def delete_doctor(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    if doctor:
        db.session.delete(doctor)
        db.session.commit()
        flash('Dokter berhasil dihapus!', 'success')
    else:
        flash('Dokter tidak ditemukan!', 'error')
    return redirect(url_for('view_database'))  # Redirect to view_database

@app.route('/edit_patient/<int:patient_id>', methods=['GET', 'POST'])
def edit_patient(patient_id):
    patient = Patient.query.get(patient_id)
    if request.method == 'POST':
        try:
            patient.name = request.form['name']
            patient.gender = request.form['gender']
            patient.birth_date = request.form['birth_date']
            patient.address = request.form['address']
            patient.phone = request.form['phone']
            db.session.commit()
            flash('Pasien berhasil diperbarui!', 'success')
            return redirect(url_for('view_database'))  # Redirect to view_database
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('view_database'))  # Redirect to view_database
    return render_template('edit_patient.html', patient=patient)

@app.route('/delete_patient/<int:patient_id>', methods=['POST'])
def delete_patient(patient_id):
    patient = Patient.query.get(patient_id)
    if patient:
        db.session.delete(patient)
        db.session.commit()
        flash('Pasien berhasil dihapus!', 'success')
    else:
        flash('Pasien tidak ditemukan!', 'error')
    return redirect(url_for('view_database'))  # Redirect to view_database

@app.route('/edit_room/<int:room_id>', methods=['GET', 'POST'])
def edit_room(room_id):
    room = Room.query.get(room_id)
    if request.method == 'POST':
        try:
            room.room_number = request.form['room_number']
            room.room_type = request.form['room_type']
            room.status = request.form['status']  # Ensure status is updated
            db.session.commit()
            flash('Ruangan berhasil diperbarui!', 'success')
            return redirect(url_for('view_database'))  # Redirect to view_database
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('view_database'))  # Redirect to view_database
    return render_template ('edit_room.html', room=room)

@app.route('/delete_room/<int:room_id>', methods=['POST'])
def delete_room(room_id):
    room = Room.query.get(room_id)
    if room:
        db.session.delete(room)
        db.session.commit()
        flash('Ruangan berhasil dihapus!', 'success')
    else:
        flash('Ruangan tidak ditemukan!', 'error')
    return redirect(url_for('view_database'))  # Corrected redirect

@app.route('/edit_medicine/<int:medicine_id>', methods=['GET', 'POST'])
def edit_medicine(medicine_id):
    medicine = Medicine.query.get(medicine_id)
    if request.method == 'POST':
        try:
            medicine.name = request.form['name']
            medicine.dosage = request.form['dosage']
            medicine.expiration_date = request.form['expiration_date']
            db.session.commit()
            flash('Obat berhasil diperbarui!', 'success')
            return redirect(url_for('view_database'))  # Redirect to view_database
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('view_database'))  # Redirect to view_database
    return render_template('edit_medicine.html', medicine=medicine)

@app.route('/delete_medicine/<int:medicine_id>', methods=['POST'])
def delete_medicine(medicine_id):
    # Check if the medicine is referenced in any transactions
    if Transaction.query.filter_by(medicine_id=medicine_id).count() > 0:
        flash('Obat tidak dapat dihapus karena masih digunakan dalam transaksi!', 'error')
        return redirect(url_for('view_database'))
    
    medicine = Medicine.query.get(medicine_id)
    if medicine:
        db.session.delete(medicine)
        db.session.commit()
        flash('Obat berhasil dihapus!', 'success')
    else:
        flash('Obat tidak ditemukan!', 'error')
    return redirect(url_for('view_database'))

@app.route('/edit_transaction/<int:transaction_id>', methods=['GET', 'POST'])
def edit_transaction(transaction_id):
    transaction = Transaction.query.get(transaction_id)
    if request.method == 'POST':
        try:
            medicine_id = request.form['medicine_id']
            if not medicine_id:
                flash('ID Obat tidak boleh kosong!', 'error')
                return redirect(url_for('edit_transaction', transaction_id=transaction_id))
            
            transaction.transaction_date = request.form['transaction_date']
            transaction.amount = float(request.form['amount'].replace('.', '').replace(',', ''))
            transaction.payment_method = request.form['payment_method']
            transaction.status = request.form['status']
            transaction.medicine_id = medicine_id  # Ensure this is set correctly
            db.session.commit()
            flash('Transaksi berhasil diperbarui!', 'success')
            return redirect(url_for('view_database'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('view_database'))
    return render_template('edit_transaction.html', transaction=transaction)

@app.route('/delete_transaction/<int:transaction_id>', methods=['POST'])
def delete_transaction(transaction_id):
    transaction = Transaction.query.get(transaction_id)
    if transaction:
        db.session.delete(transaction)
        db.session.commit()
        flash('Transaksi berhasil dihapus!', 'success')
    else:
        flash('Transaksi tidak ditemukan!', 'error')
    return redirect(url_for('view_database'))  # Redirect to view_database

@app.route('/edit_medical_record/<int:record_id>', methods=['GET', 'POST'])
def edit_medical_record(record_id):
    record = MedicalRecord.query.get(record_id)
    if request.method == 'POST':
        try:
            patient_id = request.form['patient_id']
            if not patient_id:
                flash('Patient ID cannot be empty!', 'error')
                return redirect(url_for('edit_medical_record', record_id=record_id))
            
            record.patient_id = patient_id
            record.doctor_id = request.form['doctor_id']
            record.disease = request.form['disease']
            record.service_type = request.form['service_type']
            db.session.commit()
            flash('Rekam medis berhasil diperbarui!', 'success')
            return redirect(url_for('view_database'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('view_database'))
    return render_template('edit_medical_record.html', record=record)

@app.route('/delete_medical_record/<int:record_id>', methods=['POST'])
def delete_medical_record(record_id):
    record = MedicalRecord.query.get(record_id)
    if record:
        db.session.delete(record)
        db.session.commit()
        flash('Rekam medis berhasil dihapus!', 'success')
    else:
        flash('Rekam medis tidak ditemukan!', 'error')
    return redirect(url_for('view_database'))  # Redirect to view_database

@app.route('/api/medical_record/<int:medical_record_id>', methods=['GET'])
def get_medical_record(medical_record_id):
    medical_record = MedicalRecord.query.get(medical_record_id)
    if medical_record:
        patient = Patient.query.get(medical_record.patient_id)
        doctor = Doctor.query.get(medical_record.doctor_id)
        return jsonify({
            'patient': {
                'name': patient.name,
                'address': patient.address,
                'phone': patient.phone,
                'birth_date': patient.birth_date.strftime('%d/%m/%Y'),
                'gender': patient.gender
            },
            'doctor': {
                'name': doctor.name,
                'phone': doctor.phone,
                'specialty': doctor.specialty
            }
        })
    return jsonify({'error': 'Medical Record tidak ditemukan!'}), 404

@app.route('/transactions', methods=['GET', 'POST'])
def transactions():
    if request.method == 'POST':
        try:
            transaction_date = request.form['transaction_date']
            amount = request.form['amount'].replace('.', '').replace(',', '')  # Remove currency formatting
            payment_method = request.form['payment_method'].strip()
            status = request.form['status'].strip()
            medical_record_id = request.form['medical_record_id'].strip()

            # Validate medical_record_id
            if not medical_record_id:
                flash('Medical Record ID harus diisi!', 'error')
                return redirect(url_for('transactions'))

            # Fetch medical record
            medical_record = MedicalRecord.query.get(medical_record_id)
            if not medical_record:
                flash('Medical Record tidak ditemukan!', 'error')
                return redirect(url_for('transactions'))

            # Fetch patient and doctor
            patient = Patient.query.get(medical_record.patient_id)
            doctor = Doctor.query.get(medical_record.doctor_id)

            # Prepare to create a new transaction
            new_transaction = Transaction(
                transaction_date=transaction_date,
                amount=float(amount),
                payment_method=payment_method,
                status=status,
                patient_id=patient.id,
                medical_record_id=medical_record.id
            )

            # Handle optional medicines
            medicine_ids = request.form.getlist('medicine_id')
            medicine_quantities = request.form.getlist('medicine_quantity')

            if medicine_ids and medicine_quantities:
                for medicine_id, quantity in zip(medicine_ids, medicine_quantities):
                    if medicine_id and quantity:
                        new_transaction.medicine_id = int(medicine_id)
                        new_transaction.medicine_quantity = int(quantity)

            # Add transaction to the database
            db.session.add(new_transaction)
            db.session.commit()

            flash('Transaksi berhasil ditambahkan!', 'success')
            return redirect(url_for('transactions'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('transactions'))

    # Fetch all transactions
    transactions = Transaction.query.all()
    formatted_transactions = [(t, format_rupiah(t.amount)) for t in transactions]
    return render_template('transactions.html', transactions=formatted_transactions)

#route print pdf
@app.route('/print_receipt_pdf/<int:transaction_id>')
def print_receipt_pdf(transaction_id):
    transaction = Transaction.query.get(transaction_id)
    if transaction is None:
        flash('Transaksi tidak ditemukan!', 'error')
        return redirect(url_for('transactions'))

    # Fetch the associated patient and doctor
    patient = Patient.query.get(transaction.patient_id)
    medical_record = MedicalRecord.query.get(transaction.medical_record_id)
    doctor = Doctor.query.get(medical_record.doctor_id) if medical_record else None

    # Render HTML for the receipt
    html_content = render_template('receipt.html', transaction=transaction, patient=patient, doctor=doctor)

    # Define path to save the PDF
    pdf_path = f"receipt_{transaction_id}.pdf"

    # Convert HTML to PDF
    if convert_html_to_pdf(html_content, pdf_path):
        flash(f"Struk berhasil dibuat dan disimpan di {pdf_path}", 'success')
        return redirect(url_for('transactions'))
    else:
        flash("Gagal membuat struk PDF", 'error')
        return redirect(url_for('transactions'))

def convert_html_to_pdf(html_string, pdf_path):
    # Path to wkhtmltopdf
    config_path = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
    config = pdfkit.configuration(wkhtmltopdf=config_path)

    # Create a PDF file from the HTML string
    pdfkit.from_string(html_string, pdf_path, configuration=config)
    return True


# Route untuk Rekam Medis
@app.route('/medical_records', methods=['GET', 'POST'])
def medical_records():
    from models import MedicalRecord
    if request.method == 'POST':
        try:
            patient_id = request.form['patient_id']
            doctor_id = request.form['doctor_id']
            disease = request.form['disease']
            service_type = request.form['service_type']
            
            new_record = MedicalRecord(
                patient_id=patient_id,
                doctor_id=doctor_id,
                disease=disease,
                service_type=service_type
            )
            
            db.session.add(new_record)
            db.session.commit()
            
            flash('Rekam medis berhasil ditambahkan!', 'success')
            return redirect(url_for('medical_records'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            return redirect(url_for('medical_records'))
    
    records = MedicalRecord.query.all()
    return render_template('medical_records.html', records=records)

if __name__ == '__main__':
    app.run(debug=True)