from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import Base, engine, get_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        yield
    finally:
        engine.dispose()

app = FastAPI(title='Cloud Service Monitoring API', version='1.0.0', lifespan=lifespan)

@app.get('/')
def root():
    return {'message': 'Cloud Monitoring API is running', 'version': '1.0.0'}

@app.get('/health')
def health_check():
    return {'status': 'healthy'}

@app.get('/ready')
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text('SELECT 1'))
        return {'status': 'ready', 'database': 'connected'}
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail='Database unavailable')

@app.post('/services', response_model=schemas.ServiceResponse, status_code=201)
def create_service(service: schemas.ServiceCreate, db: Session = Depends(get_db)):
    record = models.Service(name=service.name, status=service.status)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@app.get('/services', response_model=list[schemas.ServiceResponse])
def get_services(db: Session = Depends(get_db)):
    return db.query(models.Service).all()

def find_service(service_id: int, db: Session):
    service = db.get(models.Service, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail='Service not found')
    return service

@app.get('/services/{service_id}', response_model=schemas.ServiceResponse)
def get_service(service_id: int, db: Session = Depends(get_db)):
    return find_service(service_id, db)

@app.patch('/services/{service_id}', response_model=schemas.ServiceResponse)
def update_service(service_id: int, data: schemas.ServiceUpdate, db: Session = Depends(get_db)):
    service = find_service(service_id, db)
    service.status = data.status
    db.commit()
    db.refresh(service)
    return service

@app.delete('/services/{service_id}')
def delete_service(service_id: int, db: Session = Depends(get_db)):
    db.delete(find_service(service_id, db))
    db.commit()
    return {'message': 'Service deleted'}

@app.get('/summary')
def service_summary(db: Session = Depends(get_db)):
    services = db.query(models.Service).all()
    return {'total': len(services), **{status: sum(s.status == status for s in services) for status in ('healthy', 'unhealthy', 'degraded')}}
