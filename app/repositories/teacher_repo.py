from app.database import fetch_one, fetch_all

async def get_teacher_by_email(email: str):
    query = "SELECT id, full_name, email, password_hash, department FROM teachers WHERE email = $1"
    return await fetch_one(query, email)

async def get_teacher_by_id(teacher_id: int):
    query = "SELECT id, full_name, email, department FROM teachers WHERE id = $1"
    return await fetch_one(query, teacher_id) 

async def create_teacher(full_name: str, email: str, password_hash: str, department: str | None = None):
    query = """
        INSERT INTO teachers (full_name, email, password_hash, department)
        VALUES ($1, $2, $3, $4)
        RETURNING id, full_name, email, department
    """
    return await fetch_one(query, full_name, email, password_hash, department)