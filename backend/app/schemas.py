from pydantic import BaseModel

class CreateUserRequest(BaseModel):
    display_name: str
    sport: str

class SetGoldenTemplateRequest(BaseModel):
    video_name: str


class UpdateBallDetectorSettingsRequest(BaseModel):
    backend: str
    owlv2_confidence: float | None = None
    grounding_dino_confidence: float | None = None
