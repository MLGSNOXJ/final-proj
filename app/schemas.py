from typing import Annotated, Literal
from pydantic import BaseModel, Field, SecretStr, ConfigDict

Cm = Annotated[float, Field(gt=0, le=100, strict=True)]


class Flower(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sepal_length: Cm
    sepal_width: Cm
    petal_length: Cm
    petal_width: Cm


class Result(BaseModel):
    id: int
    features: Flower
    species: Literal["setosa", "versicolor", "virginica"]


class Info(BaseModel):
    description: str
    model: str


class Login(BaseModel):
    username: str
    password: SecretStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
