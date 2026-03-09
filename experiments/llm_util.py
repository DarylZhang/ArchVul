import os
import json
import re
import anthropic
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

class LLMUtil:
    def __init__(self, timeout=60.0):
        self.openai_client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"), 
            timeout=timeout
        )
        self.anthropic_client = anthropic.Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY"),
            timeout=timeout
        )

    def _extract_json(self, text):
        """Extracts and cleans JSON from LLM response."""
        try:
            # Try to find JSON block
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                text = match.group(0)
            
            # Remove literal control characters (except common ones if needed, but strict=False handles them)
            # Actually, most "Invalid control character" errors in JSON strings come from raw \n or \t.
            # strict=False covers this, but if it still fails, the character might be truly invalid.
            return json.loads(text, strict=False)
        except Exception as e:
            print(f"DEBUG: JSON parsing failed. raw text: {repr(text)}")
            raise ValueError(f"Failed to parse JSON: {e}")

    def call_chatgpt(self, prompt, model="gpt-4o", temperature=1.0):
        """Calls ChatGPT and returns a parsed JSON response."""
        try:
            response = self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are a senior security researcher. You must respond in valid JSON format only."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=temperature
            )
            return self._extract_json(response.choices[0].message.content)
        except Exception as e:
            error_msg = str(e)
            print(f"OpenAI API Error: {error_msg}")
            return {"error": error_msg, "is_vulnerable": None, "explanation": "Failed to call OpenAI API"}

    def call_claude(self, prompt, model="claude-3-haiku-20240307", temperature=1.0):
        """Calls Claude and returns a parsed JSON response."""
        try:
            response = self.anthropic_client.messages.create(
                model=model,
                max_tokens=4096,
                temperature=temperature,
                system="You are a senior security researcher. You must respond in valid JSON format only.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            content = response.content[0].text
            return self._extract_json(content)
        except Exception as e:
            error_msg = str(e)
            print(f"Anthropic API Error: {error_msg}")
            return {"error": error_msg, "is_vulnerable": None, "explanation": "Failed to call Anthropic API"}
