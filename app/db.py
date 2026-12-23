import os
from sqlalchemy import JSON, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    features: Mapped[dict] = mapped_column(JSON)
    species: Mapped[str]


engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


def session():
    with Session(engine, expire_on_commit=False) as db:
        yield db


def history(db, species, limit, offset):
    query = select(Prediction)
    if species is not None:
        query = query.where(Prediction.species == species)
    return db.scalars(query.order_by(Prediction.id).offset(offset).limit(limit)).all()
