import base64
import logging
from typing import List, Dict, Optional, Union, Any
from openai import OpenAI
import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from ..config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class OpenAIClient:
    def __init__(self, api_key: str):
        self.client = OpenAI(api_key=api_key)
        self.conversation_history: Dict[str, List[Dict]] = {}

    def _get_conversation_key(self, channel: str, thread_ts: str) -> str:
        """Generate a unique key for a conversation."""
        return f"{channel}:{thread_ts}"

    def _update_conversation_history(self, channel: str, thread_ts: str, 
                                   role: str, content: Union[str, List[Dict]]) -> None:
        """Update the conversation history for a thread."""
        key = self._get_conversation_key(channel, thread_ts)
        if key not in self.conversation_history:
            self.conversation_history[key] = []
        
        # Keep only the last N messages
        max_history = settings.conversation.max_history_messages
        if len(self.conversation_history[key]) >= max_history:
            self.conversation_history[key] = self.conversation_history[key][-max_history:]
        
        self.conversation_history[key].append({
            "role": role,
            "content": content
        })

    def _get_conversation_context(self, channel: str, thread_ts: str) -> List[Dict]:
        """Get the conversation context for a thread."""
        key = self._get_conversation_key(channel, thread_ts)
        return self.conversation_history.get(key, [])

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate_text_response(self, content: str, channel: str, thread_ts: str) -> str:
        """Generate a text response using OpenAI's chat completion."""
        try:
            messages = [
                {"role": "system", "content": settings.conversation.system_prompt},
                *self._get_conversation_context(channel, thread_ts),
                {"role": "user", "content": content}
            ]

            response = self.client.chat.completions.create(
                model=settings.conversation.model,
                messages=messages,
                max_tokens=settings.conversation.max_tokens,
                temperature=settings.conversation.temperature,
                tools=settings.conversation.tools if settings.conversation.function_calling else None
            )

            response_message = response.choices[0].message
            
            # Handle function calls if present
            if response_message.tool_calls:
                tool_call = response_message.tool_calls[0]
                if tool_call.function.name == "get_current_weather":
                    # Handle weather function call
                    weather_info = self._get_weather_info(tool_call.function.arguments)
                    messages.append(response_message)
                    messages.append({
                        "role": "function",
                        "name": "get_current_weather",
                        "content": weather_info
                    })
                    
                    # Get a new response with the function result
                    response = self.client.chat.completions.create(
                        model=settings.conversation.model,
                        messages=messages,
                        max_tokens=settings.conversation.max_tokens,
                        temperature=settings.conversation.temperature
                    )
                    response_message = response.choices[0].message

            response_content = response_message.content
            self._update_conversation_history(channel, thread_ts, "assistant", response_content)
            return response_content

        except Exception as e:
            logger.error(f"Error generating text response: {str(e)}")
            raise

    def _get_weather_info(self, location: str) -> str:
        """Mock function to get weather information."""
        # In a real implementation, this would call a weather API
        return f"Weather information for {location}: Sunny, 25°C"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def analyze_code(self, code: str, analysis_type: str) -> str:
        """Analyze code using GPT-4."""
        try:
            system_prompt = {
                "review": "You are an expert code reviewer. Analyze the provided code for best practices, potential bugs, and improvement opportunities.",
                "security": "You are a security expert. Analyze the provided code for security vulnerabilities, potential exploits, and security best practices.",
                "performance": "You are a performance optimization expert. Analyze the provided code for performance bottlenecks, optimization opportunities, and best practices."
            }.get(analysis_type, "Analyze the provided code.")

            response = self.client.chat.completions.create(
                model=settings.conversation.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": code}
                ],
                max_tokens=1000,
                temperature=0.3
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error analyzing code: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate_image(self, prompt: str, style: str = "vivid", size: str = "1024x1024") -> Optional[bytes]:
        """Generate an image using DALL-E."""
        try:
            response = self.client.images.generate(
                prompt=prompt,
                n=settings.image_generation.n,
                size=size,
                model=settings.image_generation.model,
                quality=settings.image_generation.quality,
                style=style
            )
            
            image_url = response.data[0].url
            image_response = requests.get(image_url)
            image_response.raise_for_status()
            return image_response.content

        except Exception as e:
            logger.error(f"Error generating image: {str(e)}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def analyze_image(self, image_path: str, prompt: Optional[str] = None) -> str:
        """Analyze an image using GPT-4 Vision."""
        try:
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')

            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt or settings.image_analysis.analysis_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": settings.image_analysis.detail
                            }
                        }
                    ]
                }
            ]

            response = self.client.chat.completions.create(
                model=settings.image_analysis.model,
                messages=messages,
                max_tokens=settings.image_analysis.max_tokens
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error analyzing image: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate_stability_image(self, prompt: str, api_key: str, 
                               style_preset: Optional[str] = None,
                               negative_prompt: Optional[str] = None) -> Optional[bytes]:
        """Generate an image using Stability AI."""
        try:
            data = {
                "prompt": prompt,
                "aspect_ratio": settings.diffusion_image_generation.aspect_ratio,
                "mode": settings.diffusion_image_generation.mode,
                "output_format": settings.diffusion_image_generation.output_format,
                "cfg_scale": settings.diffusion_image_generation.cfg_scale,
                "clip_guidance_preset": settings.diffusion_image_generation.clip_guidance_preset,
                "height": settings.diffusion_image_generation.height,
                "width": settings.diffusion_image_generation.width,
                "samples": settings.diffusion_image_generation.samples,
                "steps": settings.diffusion_image_generation.steps
            }

            if style_preset:
                data["style_preset"] = style_preset
            if negative_prompt:
                data["negative_prompt"] = negative_prompt

            response = requests.post(
                settings.diffusion_image_generation.endpoint,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Accept": "image/*"
                },
                files={"none": ''},
                data=data
            )
            response.raise_for_status()
            return response.content

        except Exception as e:
            logger.error(f"Error generating stability image: {str(e)}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def summarize_text(self, text: str, max_length: int = 200) -> str:
        """Summarize text using GPT-4."""
        try:
            response = self.client.chat.completions.create(
                model=settings.conversation.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"Summarize the following text in {max_length} characters or less, maintaining key information:"
                    },
                    {"role": "user", "content": text}
                ],
                max_tokens=max_length,
                temperature=0.3
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error summarizing text: {str(e)}")
            raise 