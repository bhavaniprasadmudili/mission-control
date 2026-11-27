from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import current_user, get_db
from ..models import Goal, User
from ..schemas import GoalIn

router = APIRouter(prefix="/api/goals", tags=["goals"])


def _out(g: Goal) -> dict:
    return {"id": g.id, "name": g.name, "why": g.why, "weekly_target_minutes": g.weekly_target_minutes, "active": g.active}


@router.get("")
def list_goals(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_out(g) for g in db.scalars(select(Goal).where(Goal.user_id == user.id).order_by(Goal.id))]


@router.post("", status_code=201)
def create_goal(body: GoalIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = Goal(user_id=user.id, **body.model_dump())
    db.add(g)
    db.commit()
    return _out(g)


@router.put("/{goal_id}")
def update_goal(goal_id: int, body: GoalIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = db.get(Goal, goal_id)
    if not g or g.user_id != user.id:
        raise HTTPException(404, "Goal not found")
    for k, v in body.model_dump().items():
        setattr(g, k, v)
    db.commit()
    return _out(g)


@router.delete("/{goal_id}", status_code=204)
def delete_goal(goal_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = db.get(Goal, goal_id)
    if not g or g.user_id != user.id:
        raise HTTPException(404, "Goal not found")
    db.delete(g)
    db.commit()
