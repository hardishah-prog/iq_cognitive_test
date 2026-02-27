import json
import logging
import time

from groq import Groq
from pydantic import ValidationError

from app.config import get_settings
from app.schemas import LLMResponse

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    'You are an expert psychometric test generator. '\
    'Generate cognitive test questions in STRICT JSON only.'
)

USER_PROMPT_TEMPLATE = """Generate IQ cognitive test questions for difficulty: {difficulty}

Topics:
1. Analytical Reasoning
2. Pattern Recognition
3. Spatial Awareness
4. Logical Thinking
5. Memory Evaluation

For EACH topic generate:
- 3 MCQs (4 options)
- 2 Fill in the blanks
- 1 Short answer

Return STRICT JSON in this format:

{{
  "topics": [
    {{
      "topic": "Analytical Reasoning",
      "questions": [
        {{
          "type": "mcq",
          "question": "...",
          "options": ["A","B","C","D"],
          "correct_answer": "A"
        }}
      ]
    }}
  ]
}}

No explanations.
No extra text.
Only valid JSON."""


class GroqClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = Groq(api_key=settings.groq_api_key)
        self.model = settings.groq_model

    def generate_questions(self, difficulty: str, max_retries: int = 3) -> LLMResponse:
        for attempt in range(1, max_retries + 1):
            try:
                completion = self.client.chat.completions.create(
                    model=self.model,
                    temperature=0.4,
                    messages=[
                        {'role': 'system', 'content': SYSTEM_PROMPT},
                        {'role': 'user', 'content': USER_PROMPT_TEMPLATE.format(difficulty=difficulty)},
                    ],
                )
                content = completion.choices[0].message.content or ''
                parsed = json.loads(content)
                validated = LLMResponse.model_validate(parsed)
                self._validate_distribution(validated)
                return validated
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                logger.warning('Invalid LLM payload on attempt %s/%s: %s', attempt, max_retries, exc)
            except Exception as exc:  # noqa: BLE001
                logger.exception('Groq request failed on attempt %s/%s: %s', attempt, max_retries, exc)
            time.sleep(attempt)
        raise RuntimeError('Failed to generate valid questions from Groq after retries')

    @staticmethod
    def _validate_distribution(payload: LLMResponse) -> None:
        if len(payload.topics) != 5:
            raise ValueError('Exactly 5 topics are required')

        for topic in payload.topics:
            mcq = sum(1 for q in topic.questions if q.type == 'mcq')
            fill = sum(1 for q in topic.questions if q.type == 'fill_blank')
            short = sum(1 for q in topic.questions if q.type == 'short')
            if not (mcq == 3 and fill == 2 and short == 1 and len(topic.questions) == 6):
                raise ValueError(f'Invalid question distribution for topic: {topic.topic}')
