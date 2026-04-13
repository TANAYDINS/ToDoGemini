from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
#alembic.ini kısmında sqlalchemy urlsine de bu url verilir
#alembic env.py if config.config_file_name is not None: silinir logkısmı
#alembic target metada getirlir models import edilir
#envpy içine taget_metadata = models.Base.metadata yazılır
#alembic revision -m "son eklenen şey" çalıştıktan sonra version oluşur
#version içinncde upgrade ve down grade olucak
#upgrade içine op.add_column
#version içinde çıkan version 'içindeki değer '
#terminale alembic upgrade içindeki değer yazılır
#auth tarafına create user tarafına eklemeler yapılır
#create user rquest tarafına da eklenir
#downgrade ise siler op.drow_column (ekbilgi)

#DATABASE URL
DATABASE_URL = "sqlite:///./todoai_app.db"
#URLYİ ALIR VE NASIL BAĞLANTI ACICAGINI YAPAR
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
#BAĞLANDTI AÇAR BİND VAR
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
#BASE KULLANACAGIMIZ DEĞİŞKEN
Base = declarative_base()