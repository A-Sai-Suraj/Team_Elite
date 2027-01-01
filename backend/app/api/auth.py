from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, write_audit_log
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.entities import Campus, Department, User
from app.schemas.schemas import (
    CampusOut,
    DepartmentOut,
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _user_to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        campus_id=user.campus_id,
        department_id=user.department_id,
        roll_number=user.roll_number,
        program=user.program,
        is_active=user.is_active,
        campus_name=user.campus.name if user.campus else None,
        department_name=user.department.name if user.department else None,
        created_at=user.created_at,
    )


@router.get("/campuses", response_model=list[CampusOut])
def list_public_campuses(db: Session = Depends(get_db)):
    return db.query(Campus).filter(Campus.is_active == True).order_by(Campus.name.asc()).all()


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments_for_campus(campus_id: str, db: Session = Depends(get_db)):
    return (
        db.query(Department)
        .filter(Department.campus_id == campus_id, Department.is_active == True)
        .order_by(Department.name.asc())
        .all()
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    campus = db.query(Campus).filter(Campus.id == payload.campus_id, Campus.is_active == True).first()
    if not campus:
        raise HTTPException(status_code=400, detail="Selected campus not found.")

    # Self-registration is restricted to student role for security;
    # admins/staff are provisioned via Admin User Management or seed script.
    safe_role = "student"
    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=safe_role,
        campus_id=campus.id,
        department_id=None,
        roll_number=payload.roll_number,
        program=payload.program,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    write_audit_log(
        db,
        campus_id=user.campus_id,
        user_id=user.id,
        action="user.registered",
        resource_type="user",
        resource_id=user.id,
        details={"email": user.email, "role": user.role},
        request=request,
    )
    token = create_access_token(user.id, user.role, user.campus_id, user.department_id)
    return TokenResponse(access_token=token, user=_user_to_out(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated.")

    token = create_access_token(user.id, user.role, user.campus_id, user.department_id)
    write_audit_log(
        db,
        campus_id=user.campus_id,
        user_id=user.id,
        action="user.login",
        resource_type="user",
        resource_id=user.id,
        details={"role": user.role},
        request=request,
    )
    return TokenResponse(access_token=token, user=_user_to_out(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _user_to_out(current_user)


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    return {"message": "Logged out successfully"}


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user:
        # Return generic message to prevent email enumeration
        return {"message": "If an account exists for that email, a reset link has been sent."}
    reset_token = create_password_reset_token(user.email, user.id)
    resp = {"message": "If an account exists for that email, a reset link has been sent."}
    # Only expose reset token in non-production environments when SMTP is unconfigured
    if settings.APP_ENV != "production":
        resp["dev_reset_token"] = reset_token
    return resp


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    decoded = decode_token(payload.token)
    if not decoded or decoded.get("type") != "password_reset":
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")
    user = db.query(User).filter(User.id == decoded.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully. You may now sign in."}
