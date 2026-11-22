from pydantic import BaseModel, Field


class RegisterUserSchema(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class LoginUserSchema(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class RefreshTokenSchema(BaseModel):
    refresh_token: str = Field(min_length=1)
