from fastapi import FastAPI
from app.database import Base, engine
from app.routers import auth, health, trend

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="个人健康数据追踪API",
    description="提供用户注册登录、健康数据录入、趋势分析等功能的RESTful API服务",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(health.router)
app.include_router(trend.router)


@app.get("/", summary="健康检查")
def root():
    return {"message": "个人健康数据追踪API服务已启动", "version": "1.0.0"}