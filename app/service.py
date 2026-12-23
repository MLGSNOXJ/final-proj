from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier
from sqlalchemy.orm import Session
from .db import Prediction
from .schemas import Flower

iris = load_iris()
model = DecisionTreeClassifier(max_depth=3, random_state=42).fit(iris.data, iris.target)


def predict(db: Session, flower: Flower):
    values = [
        flower.sepal_length,
        flower.sepal_width,
        flower.petal_length,
        flower.petal_width,
    ]
    label = model.predict([values])[0]
    row = Prediction(
        features=flower.model_dump(), species=str(iris.target_names[label])
    )
    db.add(row)
    db.commit()
    return row
