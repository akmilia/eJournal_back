from fastapi import APIRouter, Depends, HTTPException, status
from app.services import journal_service
from app.services.journal_service import (
    get_journals_for_teacher, get_full_journal, add_column, remove_column, update_cell
) 
from app.models.journal import (
    AddColumnRequest,
    CreateGroupRequest, 
    UpdateCellRequest, 
    JournalResponse, 
    JournalListItem,
    CreateSubjectRequest,
    CreateJournalRequest
)
from app.dependencies import get_current_teacher
from app.repositories import journal_repo

router = APIRouter(prefix="/journals", tags=["journals"])

@router.get("/subjects")
async def get_subjects(teacher_id: int = Depends(get_current_teacher)):
    subjects = await journal_repo.get_teacher_subjects(teacher_id)
    return [{"id": row["id"], "name": row["name"], "credits": row["credits"]} for row in subjects]

@router.get("/subjects/{subject_id}/groups")
async def get_groups_for_subject(subject_id: int, teacher_id: int = Depends(get_current_teacher)):
    groups = await journal_repo.get_groups_by_subject(subject_id, teacher_id)
    if groups is None:
        raise HTTPException(status_code=403, detail="Нет доступа к этому предмету")
    return [
        {
            "group_id": row["group_id"],
            "group_name": row["group_name"],
            "group_subject_id": row["group_subject_id"],
            "semester": row["semester"]
        }
        for row in groups
    ]

@router.get("", response_model=list[JournalListItem])
async def list_journals(teacher_id: int = Depends(get_current_teacher)):
    rows = await get_journals_for_teacher(teacher_id)
    return [JournalListItem(**row) for row in rows]

@router.get("/{group_subject_id}", response_model=JournalResponse)
async def get_journal(group_subject_id: int, teacher_id: int = Depends(get_current_teacher)):
    data = await get_full_journal(group_subject_id, teacher_id)
    return JournalResponse(
        group_subject_id=group_subject_id,
        columns_config=data["columns_config"],
        students=data["students"]
    )

@router.post("/{group_subject_id}/columns")
async def add_column_endpoint(
    group_subject_id: int,
    req: AddColumnRequest,
    teacher_id: int = Depends(get_current_teacher)
):
    new_config = await add_column(group_subject_id, teacher_id, req.title, req.type, req.max_score)
    return {"columns_config": new_config}

@router.delete("/{group_subject_id}/columns/{column_key}")
async def delete_column_endpoint(
    group_subject_id: int,
    column_key: str,
    teacher_id: int = Depends(get_current_teacher)
):
    new_config = await remove_column(group_subject_id, teacher_id, column_key)
    return {"columns_config": new_config}

@router.patch("/records/{record_id}")
async def update_cell_endpoint(
    record_id: int,
    req: UpdateCellRequest,
    teacher_id: int = Depends(get_current_teacher)
):
    new_values = await update_cell(record_id, teacher_id, req.field, req.value)
    return {"values": new_values} 


@router.post("/subjects")
async def create_subject(
    req: CreateSubjectRequest,
    teacher_id: int = Depends(get_current_teacher)
):
    subject = await journal_service.create_subject_for_teacher(
        teacher_id, req.name, req.credits
    )
    return subject 

from app.models.journal import CreateJournalRequest

@router.post("/journals")
async def create_journal(
    req: CreateJournalRequest,
    teacher_id: int = Depends(get_current_teacher)
):
    result = await journal_service.create_journal_for_group(
        teacher_id, req.subject_id, req.group_id, req.semester
    )
    return result

@router.get("/groups")
async def get_all_groups():
    groups = await journal_repo.get_groups_all()
    return [{"id": row["id"], "name": row["name"], "course": row["course"]} for row in groups] 

# app/routers/journal.py

@router.get("/groups/all")
async def get_all_groups():
    groups = await journal_repo.get_all_groups_with_students()
    result = []
    for g in groups:
        result.append({
            "id": g["id"],
            "name": g["name"],
            "course": g["course"],
            "headman_id": g.get("headman_id"),
            "students": g.get("students") or []
        })
    return result

@router.get("/students/available")
async def get_available_students():
    """Получить студентов, которые ещё не привязаны к группе"""
    query = """
        SELECT id, full_name
        FROM students
        WHERE group_id IS NULL
        ORDER BY full_name
    """
    students = await journal_repo.fetch_all(query)
    return [{"id": s["id"], "full_name": s["full_name"]} for s in students]

@router.post("/groups")
async def create_group(request: CreateGroupRequest):
    # Создаём группу
    group = await journal_repo.create_group_with_students(
        request.name,
        request.course,
        request.student_ids
    )
    if not group:
        raise HTTPException(status_code=500, detail="Ошибка создания группы")
    
    # Добавляем новых студентов, если они указаны
    if request.new_students:
        for student_name in request.new_students:
            if student_name.strip():
                await journal_repo.create_student(student_name.strip(), group["id"])
    
    # Возвращаем обновлённый список групп
    return await journal_repo.get_all_groups_with_students()

@router.delete("/groups/{group_id}")
async def delete_group(group_id: int):
    await journal_repo.delete_group(group_id)
    return {"message": "Группа удалена"}