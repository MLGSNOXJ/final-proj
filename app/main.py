from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from . import auth, db, schemas, service

app = FastAPI(title="Iris API")
Database = Annotated[Session, Depends(db.session)]


@app.get("/info")
def info() -> schemas.Info:
    return schemas.Info(
        description="Определение вида ириса по четырём размерам в сантиметрах",
        model="DecisionTreeClassifier",
    )


@app.post("/token")
def token(login: schemas.Login) -> schemas.Token:
    return auth.issue(login)


@app.post("/forward", response_model=schemas.Result)
def forward(flower: schemas.Flower, session: Database):
    return service.predict(session, flower)


@app.get("/history", response_model=list[schemas.Result])
def history(
    session: Database,
    species: str | None = None,
    limit: int = Query(20, gt=0, le=100),
    offset: int = Query(0, ge=0),
):
    return db.history(session, species, limit, offset)


@app.delete("/history/{id}", status_code=204)
def delete(
    id: int, session: Database, user: Annotated[str, Depends(auth.current_user)]
):
    if user != "admin":
        raise HTTPException(403, "Admin only")
    row = session.get(db.Prediction, id)
    if row is None:
        raise HTTPException(404, "Prediction not found")
    session.delete(row)
    session.commit()
