from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr


class UserRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    email: EmailStr
    password: SecretStr = Field(min_length=1)
    first_name: str | None = None
    last_name: str | None = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    first_name: str | None
    last_name: str | None
    active: bool
    is_admin: bool


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str | None = None
    last_name: str | None = None


class EmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr


class LoginRequest(EmailRequest):
    password: SecretStr = Field(min_length=1)
    device_name: str | None = Field(default=None, max_length=512)
    client_name: str | None = Field(default=None, max_length=512)
    location: str | None = Field(default=None, max_length=512)


class LoginData(LoginRequest):
    user_agent: str = ""


class EmailCodeRequest(EmailRequest):
    code: SecretStr


class PasswordResetRequest(EmailCodeRequest):
    new_password: SecretStr = Field(min_length=1)


class CurrentPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: SecretStr = Field(min_length=1)


class ChangePasswordRequest(CurrentPasswordRequest):
    new_password: SecretStr = Field(min_length=1)


class ConfirmDeletionRequest(CurrentPasswordRequest):
    code: SecretStr
