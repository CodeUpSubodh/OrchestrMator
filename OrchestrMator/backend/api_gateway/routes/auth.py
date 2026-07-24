from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.models.user import User
from backend.schemas.user import UserCreate, UserResponse
from backend.shared.database import get_db
from fastapi.security import OAuth2PasswordRequestForm
from backend.api_gateway.auth import create_access_token,create_refresh_token

router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=201)
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user
    
    - **email**: User email (must be unique)
    - **password**: User password (min 8 characters)
    - **role**: User role (default: "user")
    """
    # Check if email exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="Email already registered")
    
    # Create user
    user = User(email=user_data.email, role=user_data.role or "user")
    user.set_password(user_data.password)
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user

@router.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)):

    #Get User from the data
    user =db.query(User).filter(User.email==form_data.username).first()
    #Verify the password from the model function verify_password
    if not user or not user.verify_password(form_data.password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )
    
    #Check that user is active

    if not user.is_active:
        raise HTTPException(status_code=401,detail="Account is inactive")

    #Create Tokens
    access_token = create_access_token(
        data={"user_id": user.id, "email": user.email, "role": user.role}
    )
    refresh_token = create_refresh_token(data={"user_id": user.id})

    return {
        "access_token":access_token,
        "refresh_token":refresh_token,
        "user":{
            "id":str(user.id),  # Convert UUID to string
            "email":user.email,
            "role":user.role
        }
    }



