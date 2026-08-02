import os


class Config:

    SECRET_KEY = "sams_secret_key"


    SQLALCHEMY_DATABASE_URI = (
        "mysql+pymysql://root:Brunomyfav%402018@localhost:3306/sams_database"
    )


    SQLALCHEMY_TRACK_MODIFICATIONS = False