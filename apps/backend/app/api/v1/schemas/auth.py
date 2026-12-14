from pydantic import BaseModel, ConfigDict, Field


class RegisterUserSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=3,
        max_length=32,
        description="Unique username for the account.",
        examples=["nova_user"],
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        description="Account password.",
        examples=["correct-horse-battery-staple"],
    )


class LoginUserSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32, description="Registered username.")
    password: str = Field(min_length=8, max_length=128, description="Account password.")


class RefreshTokenSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(
        min_length=1,
        description="Refresh token used to issue a new access token.",
    )


class RegisterResponse(BaseModel):
    success: bool = True
    user_id: str = Field(description="Created user's MongoDB ObjectId.")
    message: str = Field(description="Registration result message.")


class AccessTokens(BaseModel):
    access_token: str = Field(description="Short-lived bearer access token.")


class LoginResponse(BaseModel):
    success: bool = True
    user_id: str = Field(description="Authenticated user's MongoDB ObjectId.")
    tokens: AccessTokens
    message: str


class RefreshResponse(BaseModel):
    success: bool = True
    tokens: AccessTokens
    message: str


class LogoutResponse(BaseModel):
    success: bool = True
    message: str
