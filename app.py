from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = '74e5fb36f32726e37f08a3a529d403ec'

UPLOAD_FOLDER = 'static/uploads'  # folder to save images
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# create folder if not exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# MySQL configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'  # your mysql username
app.config['MYSQL_PASSWORD'] = ''  # your mysql password
app.config['MYSQL_DB'] = 'e_complaint'

mysql = MySQL(app)




# ================== HOME ==================
@app.route('/')
def home():
    return render_template('index.html')

# ================== REGISTER ==================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        cursor = mysql.connection.cursor()
        try:
            cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                           (username, email, hashed_password))
            mysql.connection.commit()  # Make sure commit is done!
            flash("Registration successful! You can now login.", "success")
            return redirect(url_for('login'))
        except Exception as e:
            mysql.connection.rollback()  # Rollback in case of error
            print("Error inserting:", e)  # Debug print
            flash("Error: Could not register. Maybe user/email already exists.", "danger")
            return redirect(url_for('register'))
        finally:
            cursor.close()
    return render_template('user_register.html')


# ================== LOGIN ==================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']  # user or worker

        cursor = mysql.connection.cursor()

        if role == 'user':
            cursor.execute("SELECT id, username, email, password FROM users WHERE email=%s", (email,))
            user = cursor.fetchone()
            cursor.close()

            if user and check_password_hash(user[3], password):
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['role'] = 'user'
                flash("User login successful!", "success")
                return redirect(url_for('dashboard'))
            else:
                flash("Invalid user credentials!", "danger")
                return redirect(url_for('login'))

        elif role == 'worker':
            cursor.execute("SELECT id, name, email, password FROM workers WHERE email=%s", (email,))
            worker = cursor.fetchone()
            cursor.close()

            if worker and check_password_hash(worker[3], password):
                session['worker_id'] = worker[0]
                session['username'] = worker[1]
                session['role'] = 'worker'
                flash("Worker login successful!", "success")
                return redirect(url_for('worker_dash'))
            else:
                flash("Invalid worker credentials!", "danger")
                return redirect(url_for('login'))

        else:
            flash("Please select a role!", "warning")
            return redirect(url_for('login'))

    return render_template('user_login.html')



# ================== DASHBOARD ==================
# ================== DASHBOARD ==================
@app.route('/dashboard')
def dashboard():
    if 'user_id' in session:
        
        cursor = mysql.connection.cursor()

        # Total complaints
        cursor.execute("SELECT COUNT(*) FROM complaints where user_id=user_id")
        total_complaints = cursor.fetchone()[0]

        # Resolved complaints
        cursor.execute("SELECT COUNT(*) FROM complaints WHERE status='resolved' and user_id=user_id")
        resolved_complaints = cursor.fetchone()[0]

        # Verified complaints (admin marked genuine)
        cursor.execute("SELECT COUNT(*) FROM complaints WHERE verification_status='verified' and user_id=user_id")
        verified_complaints = cursor.fetchone()[0]

        cursor.close()

        return render_template(
            'dashboard.html',
            username=session['username'],
            total_complaints=total_complaints,
            resolved_complaints=resolved_complaints,
            verified_complaints=verified_complaints
        )

    else:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

@app.route('/raise-complaint', methods=['GET', 'POST'])
def raise_complaint():
    if 'user_id' not in session:
        flash("Please login to raise a complaint.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        location = request.form['location']
        user_id = session['user_id']

        # handle image upload
        image_file = request.files.get('image')
        filename = None
        if image_file and allowed_file(image_file.filename):
            filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        cursor = mysql.connection.cursor()
        try:
            # Find first free worker
            cursor.execute("SELECT id FROM workers WHERE status='free' ORDER BY id ASC LIMIT 1")
            worker = cursor.fetchone()

            if worker:
                worker_id = worker[0]

                # Insert complaint
                cursor.execute(
                    "INSERT INTO complaints (user_id, title, description, location, image, assigned_worker_id, status) "
                    "VALUES (%s, %s, %s, %s, %s, %s, 'in_progress')",
                    (user_id, title, description, location, filename, worker_id)
                )

                # Update worker status to busy
                cursor.execute("UPDATE workers SET status='busy' WHERE id=%s", (worker_id,))
                mysql.connection.commit()
                flash(f"Complaint submitted and assigned to worker ID {worker_id}", "success")
            else:
                # No free workers
                cursor.execute(
                    "INSERT INTO complaints (user_id, title, description, location, image) VALUES (%s,%s,%s,%s,%s)",
                    (user_id, title, description, location, filename)
                )
                mysql.connection.commit()
                flash("Complaint submitted but no free worker available. It will be assigned later.", "info")

            return redirect(url_for('dashboard'))
        except Exception as e:
            mysql.connection.rollback()
            print("Error:", e)
            flash("Error submitting complaint.", "danger")
            return redirect(url_for('dashboard'))
        finally:
            cursor.close()

    return render_template('raise_complaint.html')

@app.route('/verify-complaint/<int:complaint_id>', methods=['POST'])
def verify_complaint(complaint_id):
    if 'user_id' not in session or session.get('role') != 'user':
        flash("Please login as user first.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    cursor = mysql.connection.cursor()

    try:
        # Only allow verifying complaints that belong to the user
        cursor.execute("SELECT assigned_worker_id FROM complaints WHERE id=%s AND user_id=%s", (complaint_id, user_id))
        complaint = cursor.fetchone()
        if not complaint:
            flash("Complaint not found!", "danger")
            return redirect(url_for('my_complaints'))

        worker_id = complaint[0]

        # Update complaint verification status
        cursor.execute(
            "UPDATE complaints SET verification_status='verified' WHERE id=%s", 
            (complaint_id,)
        )

        # Ensure worker is free (optional, if not already done when worker uploaded)
        cursor.execute(
            "UPDATE workers SET status='free' WHERE id=%s",
            (worker_id,)
        )

        mysql.connection.commit()
        flash("Complaint verified successfully!", "success")
    except Exception as e:
        mysql.connection.rollback()
        print("Error verifying complaint:", e)
        flash("Error verifying complaint!", "danger")
    finally:
        cursor.close()

    return redirect(url_for('my_complaints'))


@app.route('/my-complaints')
def my_complaints():
    if 'user_id' not in session or session.get('role') != 'user':
        flash("Please login as user first.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM complaints WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
    complaints = cursor.fetchall()
    cursor.close()

    return render_template('my_complaints.html', complaints=complaints)

@app.route('/user/leaderboard')
def user_leaderboard():
    if 'user_id' not in session or session.get('role') != 'user':
        flash("Please login as user first.", "warning")
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT username, points FROM users ORDER BY points DESC")
    leaderboard = cursor.fetchall()
    cursor.close()

    return render_template('user_leaderboard.html', leaderboard=leaderboard)


# ================== LOGOUT ==================
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))





# ================== ADMIN LOGIN ==================
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Hardcoded admin credentials
        if username == 'admin' and password == 'admin':
            session['admin_logged_in'] = True
            flash("Admin login successful!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid admin credentials!", "danger")
            return redirect(url_for('admin_login'))

    return render_template('admin_login.html')



@app.route('/admin/users')
def admin_users():
    if 'admin_logged_in' not in session:
        flash("Please login as admin first.", "warning")
        return redirect(url_for('admin_login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id, username, email, points FROM users ORDER BY id DESC")
    users = cursor.fetchall()
    cursor.close()

    return render_template('admin_users.html', users=users)

@app.route('/admin/add')
def admin_add():
    return render_template('admin_add_workers.html')

@app.route('/admin/leaderboard')
def admin_leaderboard():
    if 'admin_logged_in' not in session:
        flash("Please login as admin first.", "warning")
        return redirect(url_for('admin_login'))

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT username, points FROM users ORDER BY points DESC")
    leaderboard = cursor.fetchall()
    cursor.close()

    return render_template('leaderboard.html', leaderboard=leaderboard)



# ================== ADMIN DASHBOARD ==================

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_logged_in' in session:

        cursor = mysql.connection.cursor()

        # Total complaints
        cursor.execute("SELECT COUNT(*) FROM complaints")
        total_complaints = cursor.fetchone()[0]

        # Resolved complaints
        cursor.execute("SELECT COUNT(*) FROM complaints WHERE status='resolved'")
        resolved_complaints = cursor.fetchone()[0]

        # Verified complaints (admin marked genuine)
        cursor.execute("SELECT COUNT(*) FROM complaints WHERE verification_status='verified'")
        verified_complaints = cursor.fetchone()[0]

        cursor.close()

        return render_template(
            'admin_dashboard.html',
            total_complaints=total_complaints,
            resolved_complaints=resolved_complaints,
            verified_complaints=verified_complaints
        )

    else:
        flash("Please login as admin first.", "warning")
        return redirect(url_for('admin_login'))


# ================== ADD WORKER ==================
@app.route('/admin/add-workers', methods=['GET', 'POST'])
def admin_add_workers():
    if 'admin_logged_in' not in session:
        flash("Please login as admin first.", "warning")
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']
        location = request.form['location']

        hashed_password = generate_password_hash(password)

        cursor = mysql.connection.cursor()
        try:
            cursor.execute(
                "INSERT INTO workers (name, password, location) VALUES (%s, %s, %s)",
                (name, hashed_password, location)
            )
            mysql.connection.commit()
            flash(f"Worker {name} added successfully!", "success")
            return redirect(url_for('admin_add_workers'))
        except Exception as e:
            mysql.connection.rollback()
            print("Error inserting worker:", e)
            flash("Error adding worker. Please try again.", "danger")
            return redirect(url_for('admin_add_workers'))
        finally:
            cursor.close()

    return render_template('admin_add_workers.html')


@app.route('/admin/complaints')
def admin_complaints():
    # Only admin can access
    if 'admin_logged_in' not in session:
        flash("Please login as admin first.", "warning")
        return redirect(url_for('admin_login'))

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT c.id, c.title, u.username, c.status, c.verification_status, c.resolved_image, c.admin_verification, c.user_id
        FROM complaints c
        JOIN users u ON c.user_id = u.id
        ORDER BY c.created_at DESC
    """)
    complaints = cursor.fetchall()
    cursor.close()

    return render_template('admin_complaints.html', complaints=complaints)

@app.route('/admin/verify-complaint/<int:complaint_id>/<string:action>')
def admin_verify_complaint(complaint_id, action):
    # Only admin
    if 'admin_logged_in' not in session:
        flash("Please login as admin first.", "warning")
        return redirect(url_for('admin_login'))

    cursor = mysql.connection.cursor()
    try:
        # Get user id of the complaint
        cursor.execute("SELECT user_id FROM complaints WHERE id=%s", (complaint_id,))
        user = cursor.fetchone()
        if not user:
            flash("Complaint not found!", "danger")
            return redirect(url_for('admin_complaints'))
        user_id = user[0]

        if action == 'genuine':
            # Update complaint as genuine
            cursor.execute("UPDATE complaints SET admin_verification='genuine' WHERE id=%s", (complaint_id,))
            # Add 10 points to user
            cursor.execute("UPDATE users SET points = points + 10 WHERE id=%s", (user_id,))
        elif action == 'fake':
            # Mark as fake
            cursor.execute("UPDATE complaints SET admin_verification='fake' WHERE id=%s", (complaint_id,))
        else:
            flash("Invalid action!", "warning")
            return redirect(url_for('admin_complaints'))

        mysql.connection.commit()
        flash("Complaint updated successfully!", "success")
    except Exception as e:
        mysql.connection.rollback()
        print("Error:", e)
        flash("Error updating complaint!", "danger")
    finally:
        cursor.close()

    return redirect(url_for('admin_complaints'))


# ================== ADMIN LOGOUT ==================
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash("Admin logged out.", "info")
    return redirect(url_for('admin_login'))


@app.route('/worker_dash')
def worker_dash():
    if 'worker_id' in session and session.get('role') == 'worker':
        worker_name = session.get('username')  # get worker name from session
        return render_template("worker_dash.html", worker_name=worker_name)
    else:
        flash("Please login as worker first.", "warning")
        return redirect(url_for('login'))


@app.route('/worker/dashboard')
def worker_dashboard():
    if 'worker_id' in session and session.get('role') == 'worker':
        cursor = mysql.connection.cursor()
        # Get assigned complaints
        cursor.execute("SELECT * FROM complaints WHERE assigned_worker_id=%s AND status IN ('in_progress','pending')",
                       (session['worker_id'],))
        assigned_complaints = cursor.fetchall()
        cursor.close()
        return render_template('worker_dashboard.html', username=session['username'], complaints=assigned_complaints)
    else:
        flash("Please login as worker first.", "warning")
        return redirect(url_for('login'))

@app.route('/update-task/<int:complaint_id>', methods=['GET', 'POST'])
def update_task(complaint_id):
    if 'worker_id' not in session or session.get('role') != 'worker':
        flash("Please login as worker first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        resolved_file = request.files.get('resolved_image')
        if not resolved_file or not allowed_file(resolved_file.filename):
            flash("Please upload a valid image.", "warning")
            return redirect(url_for('update_task', complaint_id=complaint_id))

        filename = secure_filename(resolved_file.filename)
        resolved_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        cursor = mysql.connection.cursor()
        try:
            # Update complaint with resolved image and mark as resolved
            cursor.execute(
                "UPDATE complaints SET resolved_image=%s, status='resolved' WHERE id=%s AND assigned_worker_id=%s",
                (filename, complaint_id, session['worker_id'])
            )

            # Free the worker
            cursor.execute(
                "UPDATE workers SET status='free' WHERE id=%s",
                (session['worker_id'],)
            )

            mysql.connection.commit()
            flash("Complaint marked as resolved!", "success")
        except Exception as e:
            mysql.connection.rollback()
            print("Error updating task:", e)
            flash("Error updating task.", "danger")
        finally:
            cursor.close()

        return redirect(url_for('worker_dash'))

    # GET request → show update form
    return render_template('update_task.html', complaint_id=complaint_id)

@app.route('/worker/assigned-tasks')
def worker_assigned_tasks():
    if 'worker_id' not in session or session.get('role') != 'worker':
        flash("Please login as worker first.", "warning")
        return redirect(url_for('login'))

    worker_id = session['worker_id']
    cursor = mysql.connection.cursor()

    # Fetch only relevant fields: complaint id, title, user name, status, verification_status
    cursor.execute("""
        SELECT c.id, c.title, u.username, c.status, c.verification_status
        FROM complaints c
        JOIN users u ON c.user_id = u.id
        WHERE c.assigned_worker_id=%s
        ORDER BY c.created_at DESC
    """, (worker_id,))

    tasks = cursor.fetchall()
    cursor.close()

    return render_template('worker_assigned_tasks.html', tasks=tasks)




# ================== RUN APP ==================
if __name__ == '__main__':
    
    app.run(debug=True)
