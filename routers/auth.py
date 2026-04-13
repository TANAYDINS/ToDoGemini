from typing import Annotated
from fastapi import APIRouter, Depends,HTTPException,Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette import status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from starlette.requests import Request

from database import SessionLocal
from models import User
from passlib.context import CryptContext
from jose import jwt , JWTError
from datetime import timedelta,timezone,datetime
from fastapi.templating import Jinja2Templates

router = APIRouter(
    prefix="/auth",
    tags=["authentication"],

)
templates = Jinja2Templates(directory="templates")
#jinja ile bağladık
SECRET_KEY = "px7yujyzte6pzybn7tcyob40rfr4huidv6ctxvobyt7ke7rtmgu8vw612ghwdwvd"
ALGORITHM = "HS256"

def get_db():
    db = SessionLocal()
    try :
        #session localde kullanılırken yield kullanmak daha doğru returnle aynı
        yield db
    finally:
        db.close()
#session işlem yapmayı sağlıyan araç
db_dependency = Annotated[Session,Depends(get_db)]
bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="/auth/token")
class CreateUserRequest(BaseModel):
   username: str
   email: str
   first_name: str
   last_name: str
   password: str
   role: str
   phone_number: str


class Token(BaseModel):
    access_token: str
    token_type: str

def create_access_token(username:str,user_id:int,role:str,expires_delta:timedelta):
    payload = {'sub':username, 'id':user_id,'role':role}
    expires = datetime.now(timezone.utc) + expires_delta
    payload.update({'exp':expires})
    return jwt.encode(payload,SECRET_KEY,algorithm=ALGORITHM)


def authenticate_user(username: str, password: str,db):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return False
    if not bcrypt_context.verify(password, user.hashed_password):
    #parola ve db parolasını kontrol eder
        return False
    return user


async def get_current_user(token:Annotated[str,Depends(oauth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        user_id = payload.get("id")
        role = payload.get("role")
        if username is None or user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Username or ID is invalid")
        return{'username':username,'id':user_id,'role':role}
    except JWTError:
        raise  HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="token is invalid")

#login page yönlendirme
@router.get("/login-page")
def render_login_page(request: Request):
    return templates.TemplateResponse("login.html",{"request":request})
#register page yönlendirme
@router.get("/register-page")
def render_register_page(request: Request):
    return templates.TemplateResponse("register.html",{"request":request})



@router.post("/",status_code=status.HTTP_201_CREATED)
async def create_user(db:db_dependency, create_user: CreateUserRequest):
  user = User(
      username=create_user.username,
      email=create_user.email,
      first_name=create_user.first_name,
      last_name=create_user.last_name,
      role=create_user.role,
      is_active=True,
      hashed_password=bcrypt_context.hash(create_user.password),
      phone_number=create_user.phone_number
  )
  db.add(user)
  db.commit()

@router.post("/token",response_model=Token)
async def login_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm,Depends()],db: db_dependency):
    user = authenticate_user(form_data.username, form_data.password, db)

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Incorrect username or password")
    token = create_access_token(user.username,user.id, user.role,timedelta(minutes=60))
    return {"access_token":token,"token_type":"bearer"}