from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash
import google.generativeai as genai
import random
import os
import PyPDF2
from dotenv import load_dotenv
load_dotenv()
# Flask App
app = Flask(__name__)
API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-2.0-flash")
UPLOAD_FOLDER = 'uploads'

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# =========================
# DATABASE CONFIG
# =========================

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hiresense.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# =========================
# MAIL CONFIG
# =========================

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True

# YOUR EMAIL
app.config['MAIL_USERNAME'] = 'YOUR_EMAIL@gmail.com'

# APP PASSWORD
app.config['MAIL_PASSWORD'] = 'YOUR_APP_PASSWORD'

# =========================
# INITIALIZE
# =========================

db = SQLAlchemy(app)

mail = Mail(app)

# =========================
# GLOBAL VARIABLES
# =========================

generated_otp = ""
reset_email = ""

# =========================
# DATABASE MODEL
# =========================

class User(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    fullname = db.Column(db.String(100))

    email = db.Column(db.String(100), unique=True)

    password = db.Column(db.String(255))

class Resume(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    filename = db.Column(db.String(200))

    extracted_text = db.Column(db.Text)

    score = db.Column(db.Integer)

# =========================
# HOME PAGE
# =========================
@app.route('/')
def home():
    return render_template('index.html')
# =========================
# RESUME UPLOAD
# =========================

@app.route('/upload-resume', methods=['POST'])
def upload_resume():

    if 'resume' not in request.files:
        return "No File Uploaded"

    file = request.files['resume']

    if file.filename == '':
        return "No Selected File"

    filepath = os.path.join(
        app.config['UPLOAD_FOLDER'],
        file.filename
    )

    file.save(filepath)

    text = ""

    with open(filepath, 'rb') as pdf_file:

        reader = PyPDF2.PdfReader(pdf_file)

        for page in reader.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text

    # Gemini AI Analysis

    prompt = f"""
    Analyze this resume and provide:

    1. Resume Score out of 100
    2. Skills Found
    3. Strengths
    4. Weaknesses
    5. Suggestions for Improvement

    Resume:

    {text}
    """

    response = model.generate_content(prompt)

    ai_feedback = response.text

    # Skill Extraction

    skills = [
        "python",
        "flask",
        "sql",
        "mysql",
        "html",
        "css",
        "javascript",
        "github"
    ]

    found_skills = []

    score = 0

    for skill in skills:

        if skill.lower() in text.lower():

            found_skills.append(skill)

            score += 10

    if score > 100:
        score = 100

    # Save Resume

    new_resume = Resume(
        filename=file.filename,
        extracted_text=text,
        score=score
    )

    db.session.add(new_resume)

    db.session.commit()

    return f"""
    <h2>Resume Uploaded Successfully 🚀</h2>

    <h3>Resume Score: {score}/100</h3>

    <h3>Skills Found:</h3>

    <p>{', '.join(found_skills)}</p>

    <hr>

    <h3>AI Analysis:</h3>

    <pre>{ai_feedback}</pre>

    <hr>

    <h3>Extracted Resume Text:</h3>

    <p>{text}</p>
    """
# =========================
# SIGNUP
# =========================

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == 'POST':
        print(request.form)

        fullname = request.form.get('fullname')
        email = request.form['email']
        password = request.form['password']

        # Check if email already exists
        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            return "Email already registered"

        # Hash password
        hashed_password = generate_password_hash(password)

        new_user = User(
            fullname=fullname,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        return render_template(
            'login.html',
            message="Registration Successful. Please Login."
        )

    return render_template('signup.html')

# =========================
# LOGIN
# =========================

@app.route('/login', methods=['GET', 'POST'])
def login():

    message = ""

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            return redirect('/dashboard')

        else:

            message = "Invalid Email or Password"

    return render_template(
        'login.html',
        message=message
    )
@app.route('/dashboard')
def dashboard():

    return render_template('dashboard.html')

# =========================
# FORGOT PASSWORD
# =========================

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():

    global generated_otp
    global reset_email

    message = ""

    if request.method == 'POST':

        email = request.form['email']

        user = User.query.filter_by(email=email).first()

        if user:

            otp = random.randint(100000, 999999)

            generated_otp = str(otp)

            reset_email = email

            # SEND EMAIL
            #msg = Message(
                #'HireSense AI Password Reset OTP',
                #sender=app.config['MAIL_USERNAME'],
                #recipients=[email]
            #)

            #msg.body = f'Your OTP is: {generated_otp}'

            #mail.send(msg)
         
            return render_template(
                'verify_otp.html',
                success="OTP Sent Successfully"
            )

        else:

            message = "Email Not Registered"

    return render_template(
        'forgot_password.html',
        message=message
    )

# =========================
# SHOW USERS
# =========================

@app.route('/users')
def users():

    all_users = User.query.all()

    result = ""

    for user in all_users:

        result += f"""
        <h3>{user.fullname}</h3>
        <p>{user.email}</p>
        <hr>
        """

    return result

# =========================
# UPLOAD PAGE
# =========================

@app.route('/upload')
def upload():

    return render_template('upload.html')


# =========================
# DASHBOARD
# =========================



# =========================
# LOGOUT
# =========================

@app.route('/logout')
def logout():

    return redirect('/')

@app.route('/resumes')
def resumes():

    all_resumes = Resume.query.all()

    result = ""

    for resume in all_resumes:

        result += f"""
        <h3>{resume.filename}</h3>
        <p>Score: {resume.score}/100</p>
        <hr>
        """

    return result

# =========================
# MAIN
# =========================

if __name__ == '__main__':

    with app.app_context():

        db.create_all()

    app.run(debug=True, port=5001)