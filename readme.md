# 🚀 Extracta

### API Creator • Web Extractor • Website Cloner

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Flask](https://img.shields.io/badge/Flask-Backend-black)
![MongoDB](https://img.shields.io/badge/Database-MongoDB-green)
![License](https://img.shields.io/badge/License-Educational-orange)

------------------------------------------------------------------------

## 📌 Overview

Extracta is a full-stack Flask-based web application that allows users
to:

-   🔐 Register and manage accounts
-   🌐 Extract structured data from websites
-   📦 Convert CSV, Excel, JSON, and PDF files into live APIs
-   📁 Clone complete static websites
-   📊 Track extraction history
-   📥 Download data in multiple formats

This project demonstrates backend architecture, REST API design,
scraping, file handling, and database integration.

------------------------------------------------------------------------

# ✨ Key Features

## 🔐 Authentication System

-   User Signup & Login
-   Secure password hashing (Werkzeug)
-   Session-based authentication
-   Logout functionality

------------------------------------------------------------------------

## 📡 API Creator

Create dynamic APIs from:

-   Raw JSON input
-   CSV files
-   Excel files (.xls, .xlsx)
-   JSON files
-   PDF files (stored using GridFS)

Access generated APIs at:

http://localhost:5000/api/`<api_name>`{=html}

------------------------------------------------------------------------

## 🌍 Web Data Extractor

Extract website data using:

-   CSS selectors
-   HTML tag filtering
-   Sub-tag extraction
-   Automatic duplicate removal

Export options:

-   CSV
-   JSON
-   TXT
-   XLSX

------------------------------------------------------------------------

## 🧬 Website Cloner

-   Clones public websites
-   Downloads assets (CSS, JS, Images)
-   Removes scripts for safety
-   Packages into downloadable ZIP

------------------------------------------------------------------------

# 🗂 Project Structure

Final_Exctrata/ │ ├── app.py \# Main Flask application ├──
requirement.txt \# Dependencies │ ├── templates/ \# HTML templates ├──
static/ \# CSS and static files └── outputs/ \# Generated clone files

------------------------------------------------------------------------

# 🧠 Tech Stack

-   Python 3.9+
-   Flask
-   MongoDB
-   GridFS
-   Selenium
-   BeautifulSoup
-   Pandas

------------------------------------------------------------------------

# ⚙️ Installation Guide

## 1️⃣ Clone Repository

git clone `<your-repository-url>`{=html} cd Final_Exctrata

------------------------------------------------------------------------

## 2️⃣ Create Virtual Environment

python -m venv venv

Windows: venv`\Scripts`{=tex}`\activate`{=tex}

Mac/Linux: source venv/bin/activate

------------------------------------------------------------------------

## 3️⃣ Install Dependencies

pip install -r requirement.txt

If required:

pip install flask pymongo pandas selenium beautifulsoup4 lxml werkzeug
python-slugify xlsxwriter

------------------------------------------------------------------------

## 4️⃣ Setup MongoDB

Ensure MongoDB is running on:

mongodb://localhost:27017/

If needed, update URI inside app.py

------------------------------------------------------------------------

## 5️⃣ Setup ChromeDriver

-   Install Google Chrome
-   Download matching ChromeDriver version
-   Add ChromeDriver to system PATH or project folder

------------------------------------------------------------------------

# ▶️ Running the Application

Start MongoDB first.

Then run:

python app.py

Open in browser:

http://localhost:5000

------------------------------------------------------------------------

# 🔌 Main Routes

  Route                  Description
  ---------------------- --------------------
  /                      Landing Page
  /login_signup          Authentication
  /dashboard             User Dashboard
  /Extracta_Page         Web Extractor
  /clone                 Website Cloning
  /api                   API Creator
  /history               Extraction History
  /api/`<name>`{=html}   Access Created API

------------------------------------------------------------------------

# 🛡 Security Measures

-   Password hashing
-   Script removal during cloning
-   File validation
-   Slugified API names
-   Session-based authentication

------------------------------------------------------------------------

# 🚀 Future Improvements

-   JWT Authentication
-   Rate limiting
-   Docker support
-   Deployment (AWS / Render / Railway)
-   Admin analytics dashboard

------------------------------------------------------------------------

# 📄 License

This project is intended for educational and academic use.

------------------------------------------------------------------------

# ✅ Final Checklist

✔ Python installed\
✔ MongoDB running\
✔ Chrome installed\
✔ ChromeDriver installed\
✔ Dependencies installed

Run:

python app.py

Visit:

http://localhost:5000
