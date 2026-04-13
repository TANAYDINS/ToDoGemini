from fastapi import FastAPI , Request
from starlette import status
from starlette.responses import RedirectResponse
from starlette.staticfiles import StaticFiles
from fastapi.staticfiles import StaticFiles
from models import Base, Todo
from database import engine
from routers.auth import router as auth_router
from routers.todo import router as todo_router
app = FastAPI()
app.include_router(auth_router)
app.include_router(todo_router)
#Veri Tabanı Hazır Mı Kontrol Eder Hazırsa Başlatır Yoksa Oluşturur Tabloları
app.mount("/static", StaticFiles(directory="static"), name="static")
#java ile bağla
@app.get("/")
def read_root(request: Request):
    return RedirectResponse(url="/todo/todo-page",status_code=status.HTTP_302_FOUND)

Base.metadata.create_all(bind=engine)
