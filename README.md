# Online Banquet Booking System
Python, Django, MySQL. One banquet hall with lunch and dinner slots.

## Setup
    python -m venv venv
    venv\Scripts\activate          (Linux/Mac: source venv/bin/activate)
    pip install -r requirements.txt

For MySQL, create the database (`CREATE DATABASE banquet CHARACTER SET utf8mb4;`), then:

    set DB_NAME=banquet            (PowerShell: $env:DB_NAME="banquet", Linux/Mac: export DB_NAME=banquet)
    set DB_USER=root
    set DB_PASSWORD=yourpassword

Without DB_NAME the project uses SQLite.

    python manage.py makemigrations booking
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py test booking
    python manage.py runserver

Log in as the superuser and add event types and services first.
