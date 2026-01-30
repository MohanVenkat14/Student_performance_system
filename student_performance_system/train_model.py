import pandas as pd
import mysql.connector
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pickle

# MySQL connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Mohan@95501",
    database="student_performance_db"
)

query = """
SELECT sem1_gpa, sem2_gpa, sem3_gpa, sem4_gpa,
       sem5_gpa, sem6_gpa, sem7_gpa, sem8_gpa,
       attendance_percentage, behavior_score
FROM academics
"""

df = pd.read_sql(query, db)

# ---------- CREATE RISK LABEL ----------
def assign_risk(row):
    avg_gpa = (
        row['sem1_gpa'] + row['sem2_gpa'] + row['sem3_gpa'] + row['sem4_gpa'] +
        row['sem5_gpa'] + row['sem6_gpa'] + row['sem7_gpa'] + row['sem8_gpa']
    ) / 8

    if avg_gpa < 6 or row['attendance_percentage'] < 65:
        return 2   # High Risk
    elif avg_gpa < 7.5:
        return 1   # Medium Risk
    else:
        return 0   # Low Risk

df['risk'] = df.apply(assign_risk, axis=1)

X = df.drop('risk', axis=1)
y = df['risk']

# ---------- TRAIN MODEL ----------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# ---------- EVALUATION ----------
accuracy = accuracy_score(y_test, model.predict(X_test))
print("Model Accuracy:", accuracy)

# ---------- SAVE MODEL ----------
with open('model/student_risk_model.pkl', 'wb') as f:
    pickle.dump(model, f)

print("Model saved successfully")
