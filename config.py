import os

class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "SQLALCHEMY_DATABASE_URI",
        "mysql+pymysql://root:12345678@localhost:3306/myplatform"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    BASE_URL = os.getenv("BASE_URL", "http://localhost:5000")

    # EmailJS
    EMAILJS_SERVICE_ID = os.getenv("EMAILJS_SERVICE_ID", "service_e8jcmv3")
    EMAILJS_TEMPLATE_ID = os.getenv("EMAILJS_TEMPLATE_ID", "Vi6vaJdriC9_o1EF-")  # set to your real template id
    EMAILJS_PUBLIC_KEY = os.getenv("EMAILJS_PUBLIC_KEY", "Vi6vaJdriC9_o1EF-")
    EMAILJS_PRIVATE_KEY = os.getenv("EMAILJS_PRIVATE_KEY", "")  # optional (accessToken)
