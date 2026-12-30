
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, Literal


class ScamDetectionRequest(BaseModel):

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "input_type": "text",
                    "content": "Your OTP is 482910. Never share your OTP with anyone."
                },
                {
                    "input_type": "sms",
                    "content": "Your bank account will be blocked. Share your OTP immediately."
                },
                {
                    "input_type": "email",
                    "sender": "recruitment@example.com",
                    "subject": "Job Selection",
                    "content": "Pay Rs. 5000 registration fee to receive your appointment letter."
                },
                {
                    "input_type": "url",
                    "content": "https://example.com"
                }
            ]
        }
    )

    input_type: Literal[
        "url",
        "sms",
        "email",
        "text"
    ]

    content: str = Field(
        min_length=1,
        max_length=10000
    )

    sender: Optional[str] = Field(
        default=None,
        max_length=320
    )

    subject: Optional[str] = Field(
        default=None,
        max_length=500
    )


class AdminLoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=100
    )

    password: str = Field(
        min_length=1,
        max_length=200
    )
