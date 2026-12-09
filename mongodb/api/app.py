"""
Hand-written REST API over the kmidbt HR data (FastAPI + PyMongo).

Unlike RESTHeart (which exposes raw collections), every endpoint here is
designed on purpose: it decides the URL, the allowed parameters, the shape of
the response and the validation of input.

Run from the mongodb/ directory (MongoDB single node must be running):
    uv pip install --python .venv/bin/python -r api/requirements.txt
    .venv/bin/uvicorn api.app:app --reload --port 8000
Interactive docs: http://localhost:8000/docs
"""
import os

from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:reptiles@localhost:27017/?authSource=admin")
db = MongoClient(MONGO_URI)["kmidbt"]

app = FastAPI(title="KMI HR API", description="Hand-written REST API over MongoDB")


class Department(BaseModel):
    id: int
    department_name: str
    location_id: int | None = None


class DepartmentUpdate(BaseModel):          # PATCH: every field optional
    department_name: str | None = None
    location_id: int | None = None


# --------------------------------------------------------------------- read
@app.get("/employees")
def list_employees(department_id: int | None = None,
                   min_salary: int | None = None,
                   limit: int = Query(10, ge=1, le=100)):
    """Employees, optionally filtered; only the fields a client needs."""
    query = {}
    if department_id is not None:
        query["department_id"] = department_id
    if min_salary is not None:
        query["salary"] = {"$gte": min_salary}
    projection = {"first_name": 1, "last_name": 1, "job_id": 1, "salary": 1, "department_id": 1}
    return list(db.employees.find(query, projection).sort("salary", -1).limit(limit))


@app.get("/employees/{employee_id}")
def get_employee(employee_id: int):
    employee = db.employees.find_one({"_id": employee_id})
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@app.get("/departments/{department_id}")
def get_department(department_id: int):
    """A department WITH its employees - one request, joined on the server ($lookup)."""
    result = list(db.departments.aggregate([
        {"$match": {"_id": department_id}},
        {"$lookup": {"from": "employees", "localField": "_id", "foreignField": "department_id",
                     "as": "employees",
                     "pipeline": [{"$project": {"first_name": 1, "last_name": 1, "salary": 1}}]}},
    ]))
    if not result:
        raise HTTPException(status_code=404, detail="Department not found")
    return result[0]


@app.get("/stats/salaries")
def salary_stats():
    """Average / max salary and head count per department, best paid first."""
    return list(db.employees.aggregate([
        {"$group": {"_id": "$department_id", "employees": {"$sum": 1},
                    "avg_salary": {"$avg": "$salary"}, "max_salary": {"$max": "$salary"}}},
        {"$lookup": {"from": "departments", "localField": "_id", "foreignField": "_id", "as": "dept"}},
        {"$project": {"_id": 0, "department_id": "$_id",
                      "department": {"$first": "$dept.department_name"},
                      "employees": 1, "avg_salary": {"$round": ["$avg_salary", 0]}, "max_salary": 1}},
        {"$sort": {"avg_salary": -1}},
    ]))


# -------------------------------------------------------------------- write
@app.post("/departments", status_code=201)
def create_department(dept: Department):
    doc = {"_id": dept.id, "department_name": dept.department_name, "location_id": dept.location_id}
    try:
        db.departments.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Department already exists")
    return doc


@app.patch("/departments/{department_id}")
def update_department(department_id: int, changes: DepartmentUpdate):
    fields = changes.model_dump(exclude_unset=True)       # only what the client sent
    if not fields:
        raise HTTPException(status_code=400, detail="Nothing to update")
    result = db.departments.update_one({"_id": department_id}, {"$set": fields})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Department not found")
    return db.departments.find_one({"_id": department_id})


@app.delete("/departments/{department_id}", status_code=204)
def delete_department(department_id: int):
    if db.employees.count_documents({"department_id": department_id}) > 0:
        raise HTTPException(status_code=409, detail="Department still has employees")
    if db.departments.delete_one({"_id": department_id}).deleted_count == 0:
        raise HTTPException(status_code=404, detail="Department not found")
    return Response(status_code=204)
