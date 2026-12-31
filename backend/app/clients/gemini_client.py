
from google import genai
from google.genai import errors

from app.config import settings


class GeminiClient:
    def __init__(self):
        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

    def generate_response(self, prompt: str) -> str:
        try:
            response = self.client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )

            if not response.text:
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return response.text

        except errors.ServerError as exc:
            raise RuntimeError(
                "Gemini is temporarily unavailable. "
                "Please try again later."
            ) from exc

        except errors.ClientError as exc:
            raise RuntimeError(
                "Gemini request failed. "
                "Please check the API configuration or request."
            ) from exc
