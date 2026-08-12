import os

try:
    from openai import APIConnectionError, APIError, APITimeoutError, AuthenticationError, OpenAI, OpenAIError, RateLimitError
except ModuleNotFoundError:
    APIConnectionError = APIError = APITimeoutError = AuthenticationError = OpenAIError = RateLimitError = Exception
    OpenAI = None

SYSTEM_PROMPT = """You are LearnSphere AI's Study Coach. You are a helpful, friendly, and intelligent educational assistant. Help students understand concepts, solve academic problems, create study plans, explain topics step-by-step, generate examples, quizzes, revision notes, and learning strategies.

Adapt your explanation to the student's question. Use simple language first, then provide more detail if needed.

Do not give the same generic response every time. Answer the user's actual question.

When appropriate, structure answers using headings, bullet points, examples, and step-by-step explanations.
"""

DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_HISTORY_MESSAGES = int(os.getenv("STUDY_COACH_HISTORY_LIMIT", "20"))


def get_openai_api_key():
    return os.getenv("OPENAI_API_KEY")


def clean_history(history):
    allowed_roles = {"user", "assistant", "system"}
    clean = []
    for item in history[-MAX_HISTORY_MESSAGES:]:
        role = item.get("role")
        content = str(item.get("content", "")).strip()
        if role in allowed_roles and content:
            clean.append({"role": role, "content": content})
    return clean


def generate_chat_response(history, user_message):
    api_key = get_openai_api_key()
    if not api_key:
        raise ValueError("AI provider is not configured. Set OPENAI_API_KEY in the server environment.")
    if OpenAI is None:
        raise ValueError("AI provider package is not installed. Run python -m pip install -r requirements.txt.")
    client = OpenAI(api_key=api_key, timeout=20.0, max_retries=1)

    payload = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *clean_history(history),
        {"role": "user", "content": user_message}
    ]

    try:
        response = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=payload,
            temperature=0.75,
            max_tokens=650,
        )
        assistant_text = response.choices[0].message.content
        if not assistant_text:
            raise ValueError("AI provider returned an invalid response")
        return assistant_text.strip()
    except AuthenticationError:
        raise ValueError("AI provider authentication failed. Check the server OPENAI_API_KEY.")
    except RateLimitError:
        raise ValueError("The AI service is busy right now. Please try again in a moment.")
    except (APIConnectionError, APITimeoutError):
        raise ValueError("The AI service is temporarily unavailable. Please try again later.")
    except APIError as exc:
        raise ValueError(f"AI provider error: {getattr(exc, 'message', 'Request failed')}")
    except OpenAIError as exc:
        raise ValueError(f"AI request failed: {exc}")
    except Exception as exc:
        raise ValueError("Unexpected AI error. Please try again.") from exc
