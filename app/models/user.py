from datetime import datetime
from typing import Optional, List
from pydantic import EmailStr
from enum import Enum
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON


class Role(str, Enum):
    ADM = "adm"


class UserBase(SQLModel):
    email: EmailStr = Field(unique = True)
    is_active: bool = Field(default=True)
    full_name: str
    
class UserCreate(UserBase):
    password: str
    full_name: Optional[str] = None
    roles: List[Role] = Field(default = [Role.ADm])

class User(UserBase, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str
    last_login_at: Optional[datetime] = Field(default=None)
    roles: List[str] = Field(default=[Role.ADm], sa_column=Column(JSON))
