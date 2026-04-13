from http.client import responses

from fastapi import APIRouter, Depends, Path, HTTPException, APIRouter, Request, Response

from pydantic import BaseModel, Field
from pyparsing import Dict
from sqlalchemy.orm import Session
from typing import Annotated
from starlette import status
from starlette.responses import RedirectResponse

from models import Base, Todo
from database import engine ,SessionLocal
from routers.auth import get_current_user
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage , AIMessage
import markdown
from bs4 import BeautifulSoup



router = APIRouter(
    prefix="/todo",
    tags=["Todo"],
)
templates = Jinja2Templates(directory="templates")


#Veri Tabanı Hazır Mı Kontrol Eder Hazırsa Başlatır Yoksa Oluşturur Tabloları


class TodoRequest(BaseModel):
    title: str=Field(min_length=3)
    description: str=Field(min_length=3,max_length=1000)
    priority: int=Field(default=0,gt=0,lt=6)#ge=1 le=5
    completed: bool


def get_db():
    db = SessionLocal()
    try :
        #session localde kullanılırken yield kullanmak daha doğru returnle aynı
        yield db
    finally:
        db.close()
#session işlem yapmayı sağlıyan araç
db_dependency = Annotated[Session,Depends(get_db)]
user_dependency = Annotated[dict,Depends(get_current_user)]

def redirect_to_login():
    redirect_response = RedirectResponse(url="/auth/login-page",status_code=status.HTTP_302_FOUND)
    redirect_response.delete_cookie("access_token")
    return redirect_response

@router.get("/todo-page")
async def render_todo_page(request: Request,db:db_dependency):
    try:
        user = await get_current_user(request.cookies.get('access_token'))
        if user is None:
            return redirect_to_login()
        todos =db.query(Todo).filter(Todo.owner_id == user.get('id')).all()
        return templates.TemplateResponse("todo.html",{"request":request,"todos":todos,"user":user})
    except:
        return redirect_to_login()


@router.get("/add-todo-page")
async def render_todo_page(request: Request):
    try:
        user = await get_current_user(request.cookies.get('access_token'))
        if user is None:
            return redirect_to_login()
        return templates.TemplateResponse("add-todo.html",{"request":request,"user":user})
    except:
        return redirect_to_login()

@router.get("/edit-todo-page/{todo_id}")
async def render_todo_page(request: Request,todo_id: int,db:db_dependency):
    try:
        user = await get_current_user(request.cookies.get('access_token'))
        if user is None:
            return redirect_to_login()

        todo =db.query(Todo).filter(Todo.id== todo_id).first()
        return templates.TemplateResponse("edit-todo.html",{"request":request,"todo":todo,"user":user})
    except:
        return redirect_to_login()

@router.get("/")
async def read_all(user:user_dependency,db:db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return db.query(Todo).filter(Todo.owner_id==user.get("id")).all()
#veri tabanında bulduğu tüm değişiklikleri getirir
@router.get("/todo/{todo_id}",status_code=status.HTTP_200_OK)
async def get_todo_id(user:user_dependency,db:db_dependency,todo_id: int = Path(gt=0)):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    todo= db.query(Todo).filter(Todo.id == todo_id).filter(Todo.owner_id==user.get("id")).first()

    if todo is not None:
        return todo
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Not Found")

@router.post("/todo",status_code=status.HTTP_201_CREATED)
async def create_todo(user:user_dependency,db:db_dependency,todo_req: TodoRequest):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    todo= Todo(**todo_req.dict(),owner_id=user.get("id"))
    todo.description = create_todo_with_gemini(todo.description)
    db.add(todo)
    #add dedikten sonra commit ile kayıt ediyoruz
    db.commit()

@router.put("/todo/{todo_id}",status_code=status.HTTP_204_NO_CONTENT)
async def update_todo(user:user_dependency,db:db_dependency,todo_request:TodoRequest, todo_id: int = Path(gt=0)):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    todo = db.query(Todo).filter(Todo.id == todo_id).filter(Todo.owner_id==user.get("id")).first()
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Not Found")

    todo.title = todo_request.title
    todo.description= todo_request.description
    todo.priority = todo_request.priority
    todo.completed = todo_request.completed

    db.add(todo)
    db.commit()

@router.delete("/todo/{todo_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(user:user_dependency,db:db_dependency,todo_id: int = Path(gt=0)):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    todo = db.query(Todo).filter(Todo.id == todo_id).filter(Todo.owner_id==user.get("id")).first()

    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    #db.query(Todo).filter(Todo.id == todo_id).delete()
    db.delete(todo)
    db.commit()


def markdown_to_text(markdown_string):
    html = markdown.markdown(markdown_string)
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text()
    return text


def create_todo_with_gemini(todo_string: str):
    load_dotenv()
    llm = ChatGoogleGenerativeAI(
        model="gemini-3-flash-preview",
        google_api_key=os.environ.get("GOOGLE_API_KEY")
    )

    response = llm.invoke(
        [
            HumanMessage(
                content="I will provide you a todo item to add to my todo list. What I want you to do is create a longer and more comprehensive description of that todo item. My next message will be my todo."
            ),
            HumanMessage(content=todo_string)
        ]
    )

    if isinstance(response.content, list):
        text_content = " ".join(
            item["text"]
            for item in response.content
            if isinstance(item, dict) and item.get("type") == "text"
        )
        return markdown_to_text(text_content)

    return markdown_to_text(response.content)



