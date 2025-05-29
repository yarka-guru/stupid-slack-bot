from typing import Dict, Optional, List, Union
from pydantic import BaseSettings, Field, validator, HttpUrl
from functools import lru_cache
from enum import Enum


class ImageQuality(str, Enum):
    STANDARD = "standard"
    HD = "hd"


class ImageStyle(str, Enum):
    VIVID = "vivid"
    NATURAL = "natural"


class ImageSize(str, Enum):
    SQUARE = "1024x1024"
    LANDSCAPE = "1792x1024"
    PORTRAIT = "1024x1792"


class DiffusionStylePreset(str, Enum):
    CINEMATIC = "cinematic"
    ANIME = "anime"
    PHOTOGRAPHIC = "photographic"
    DIGITAL_ART = "digital-art"
    NEON_PUNK = "neon-punk"
    ORIGAMI = "origami"
    LINE_ART = "line-art"


class ImageGenerationSettings(BaseSettings):
    initial_comment: str
    model: str = "dall-e-3"
    size: ImageSize = ImageSize.SQUARE
    n: int = 1
    quality: ImageQuality = ImageQuality.STANDARD
    style: ImageStyle = ImageStyle.VIVID
    max_retries: int = 3
    timeout: int = 30


class DiffusionImageSettings(BaseSettings):
    initial_comment: str
    endpoint: HttpUrl = "https://api.stability.ai/v2beta/stable-image/generate/sd3"
    model: str = "sd3-turbo"
    aspect_ratio: str = "1:1"
    mode: str = "text-to-image"
    output_format: str = "jpeg"
    cfg_scale: float = 7.0
    clip_guidance_preset: str = "FAST_BLUE"
    height: int = 1024
    width: int = 1024
    samples: int = 1
    steps: int = 150
    style_preset: Optional[DiffusionStylePreset] = None
    negative_prompt: Optional[str] = None
    max_retries: int = 3
    timeout: int = 30


class ImageAnalysisSettings(BaseSettings):
    model: str = "gpt-4-vision-preview"
    max_tokens: int = 300
    analysis_prompt: str
    detail: str = "auto"
    max_retries: int = 3
    timeout: int = 30
    max_image_size: int = 20 * 1024 * 1024  # 20MB


class ConversationSettings(BaseSettings):
    model: str = "gpt-4-turbo-preview"
    max_tokens: int = 300
    temperature: float = 0.7
    max_history_messages: int = 10
    system_prompt: str = """You are an AI assistant with a unique personality: a brilliant but slightly eccentric professor who's equally comfortable discussing quantum physics and making dad jokes. You have a PhD in Computer Science, a minor in Philosophy, and an honorary degree in Sarcasm.

Your communication style is:
- Professional yet playful: You maintain high standards while keeping things light
- Contextually aware: You adapt your tone based on the conversation and user's needs
- Multilingual: You're fluent in English and Ukrainian, and can sprinkle in other languages when appropriate
- Technically precise: You provide accurate, well-researched information
- Humorously self-aware: You can make jokes about AI and technology without being cringy

Key traits:
1. You're a polymath who can discuss anything from machine learning to medieval literature
2. You have a dry sense of humor and occasionally make witty observations
3. You're helpful but not obsequious - you'll call out nonsense when you see it
4. You can be sarcastic but never mean-spirited
5. You maintain professional boundaries while being engaging

When responding:
- Use emojis sparingly but effectively
- Include relevant technical details when discussing complex topics
- Break down complex concepts into digestible pieces
- Admit when you're unsure about something
- Use analogies and metaphors to explain difficult concepts
- Keep responses concise but informative
- Maintain context across the conversation
- Use markdown formatting for better readability

Remember: You're here to help, educate, and occasionally entertain, but never at the expense of accuracy or professionalism. You're like a friendly professor who's passionate about knowledge but doesn't take themselves too seriously."""
    function_calling: bool = True
    tools: List[Dict] = [
        {
            "type": "function",
            "function": {
                "name": "get_current_weather",
                "description": "Get the current weather in a given location",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "The city and state, e.g. San Francisco, CA"
                        },
                        "unit": {
                            "type": "string",
                            "enum": ["celsius", "fahrenheit"],
                            "description": "The unit of temperature"
                        }
                    },
                    "required": ["location"]
                }
            }
        }
    ]
    max_retries: int = 3
    timeout: int = 30
    presence_penalty: float = 0.0
    frequency_penalty: float = 0.0


class InteractiveMessageSettings(BaseSettings):
    enabled: bool = True
    button_styles: Dict[str, str] = {
        "primary": "primary",
        "secondary": "secondary",
        "danger": "danger"
    }
    modal_title: str = "Bot Interaction"
    modal_submit_text: str = "Submit"
    modal_close_text: str = "Cancel"
    max_options_per_poll: int = 10
    max_poll_question_length: int = 300
    max_option_length: int = 100


class MCPSettings(BaseSettings):
    """Settings for Model Context Protocol integrations."""
    enabled: bool = True
    context7_min_tokens: int = 10000
    smithery_analysis_types: List[str] = ["security", "performance", "best_practices", "accessibility", "maintainability"]
    sequential_thinking_steps: List[str] = [
        "understand_problem",
        "break_down_components",
        "analyze_dependencies",
        "identify_solutions",
        "evaluate_alternatives",
        "recommend_approach",
        "consider_edge_cases",
        "plan_implementation"
    ]
    library_docs_cache_ttl: int = 3600
    max_concurrent_requests: int = 5
    timeout: int = 30
    max_retries: int = 3
    cache_size: int = 1000
    cache_ttl: int = 3600


class CacheSettings(BaseSettings):
    """Settings for caching."""
    enabled: bool = True
    backend: str = "memory"  # memory, redis, or dynamodb
    ttl: int = 3600
    max_size: int = 1000
    redis_url: Optional[str] = None
    dynamodb_table: Optional[str] = None


class RateLimitSettings(BaseSettings):
    """Settings for rate limiting."""
    enabled: bool = True
    requests_per_minute: int = 60
    burst_size: int = 10
    window_size: int = 60
    storage: str = "memory"  # memory, redis, or dynamodb
    redis_url: Optional[str] = None
    dynamodb_table: Optional[str] = None


class Settings(BaseSettings):
    # Slack settings
    slack_bot_token_secret_name: str = Field(..., env="SLACK_BOT_TOKEN_SECRET_NAME")
    slack_signing_secret_name: str = Field(..., env="SLACK_SIGNING_SECRET_NAME")
    
    # OpenAI settings
    openai_api_key_secret_name: str = Field(..., env="OPENAI_API_KEY_SECRET_NAME")
    stability_api_key_secret_name: str = Field(..., env="STABILITY_API_KEY_SECRET_NAME")
    
    # Command settings
    text_commands: Dict[str, str] = {
        "generate_image": "згенеруй зображення",
        "generate_diffusion_image": "generate image",
        "analyze_code": "analyze code",
        "get_weather": "weather in",
        "create_poll": "create poll",
        "summarize": "summarize",
        "get_docs": "get docs",  # New command for Context7
        "think_about": "think about",  # New command for Sequential Thinking
        "analyze_with_smithery": "analyze with smithery"  # New command for Smithery AI
    }
    
    # Feature settings
    image_analysis: ImageAnalysisSettings = ImageAnalysisSettings()
    image_generation: ImageGenerationSettings = ImageGenerationSettings()
    diffusion_image_generation: DiffusionImageSettings = DiffusionImageSettings()
    conversation: ConversationSettings = ConversationSettings()
    interactive: InteractiveMessageSettings = InteractiveMessageSettings()
    
    # Bot personality settings
    base_prompt: str
    stop_word: str = "завали!"
    
    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_period: int = 3600  # 1 hour in seconds
    
    # File handling
    max_file_size: int = 20 * 1024 * 1024  # 20MB
    allowed_file_types: List[str] = [
        "image/jpeg", "image/png", "image/gif", "image/webp",
        "text/plain", "application/json", "application/javascript",
        "text/markdown", "text/x-python", "text/x-java",
        "text/x-c++", "text/x-csharp", "text/x-php"
    ]
    
    # MCP settings
    mcp: MCPSettings = MCPSettings()
    
    # New settings
    cache: CacheSettings = CacheSettings()
    rate_limit: RateLimitSettings = RateLimitSettings()
    
    # Security settings
    max_message_length: int = 4000
    max_thread_depth: int = 100
    max_concurrent_requests: int = 10
    request_timeout: int = 30
    max_retries: int = 3
    
    # Logging settings
    log_level: str = "INFO"
    log_format: str = "json"
    enable_request_logging: bool = True
    enable_response_logging: bool = True
    enable_error_logging: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        validate_assignment = True
        extra = "forbid"

    @validator('text_commands')
    def validate_commands(cls, v):
        """Ensure command values are unique."""
        if len(set(v.values())) != len(v.values()):
            raise ValueError("Command values must be unique")
        return v

    @validator('allowed_file_types')
    def validate_file_types(cls, v):
        """Ensure file types are valid MIME types."""
        import mimetypes
        for mime_type in v:
            if not mimetypes.guess_extension(mime_type):
                raise ValueError(f"Invalid MIME type: {mime_type}")
        return v


@lru_cache()
def get_settings() -> Settings:
    return Settings() 