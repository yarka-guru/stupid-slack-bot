import json
import logging
import os
from typing import Dict, Any, Optional
import structlog
import asyncio
from .slack.client import SlackClient
from .slack.interactive import InteractiveHandler
from .openai.client import OpenAIClient
from .utils.secrets import SecretsManager
from .utils.mcp_handler import MCPHandler
from .config.settings import get_settings

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

# Initialize settings and clients
settings = get_settings()
secrets_manager = SecretsManager()

# Get secrets
slack_bot_token = secrets_manager.get_secret(settings.slack_bot_token_secret_name)['SLACK_BOT_TOKEN']
slack_signing_secret = secrets_manager.get_secret(settings.slack_signing_secret_name)['SLACK_SIGNING_SECRET']
openai_api_key = secrets_manager.get_secret(settings.openai_api_key_secret_name)['OPENAI_API_KEY']
stability_api_key = secrets_manager.get_secret(settings.stability_api_key_secret_name)['STABILITY_API_KEY']

# Initialize clients
slack_client = SlackClient(token=slack_bot_token)
interactive_handler = InteractiveHandler(client=slack_client.client)
openai_client = OpenAIClient(api_key=openai_api_key)

# Initialize MCP handler
mcp_handler = MCPHandler()

def lambda_handler(event: Dict[str, Any], _: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for processing Slack events.
    
    Args:
        event: The Lambda event containing the Slack event
        _: Lambda context (unused)
        
    Returns:
        Dict containing the response status code and body
    """
    logger.info("received_event", event=event)
    
    try:
        # Handle interactive messages
        if event.get('headers', {}).get('Content-Type') == 'application/x-www-form-urlencoded':
            return handle_interactive_message(event)
            
        event_body = json.loads(event.get('body', '{}'))
        
        # Handle Slack URL verification
        if 'challenge' in event_body:
            return respond_to_challenge(event_body['challenge'])
            
        # Process Slack event
        slack_event = event_body.get('event', {})
        logger.info("processing_slack_event", event=slack_event)
        
        # Ignore bot's own messages
        if slack_event.get('user') == slack_client.bot_user_id:
            return {'statusCode': 200, 'body': 'Event ignored'}
            
        # Get event details
        response_channel = slack_event.get('channel')
        thread_ts = slack_event.get('thread_ts') or slack_event.get('ts')
        
        # Get thread messages
        thread_messages = slack_client.get_thread_messages(response_channel, thread_ts)
        
        # Check if we should process this event
        if not should_process_event(thread_messages, slack_event):
            return {'statusCode': 200, 'body': 'Event skipped'}
            
        # Process the event based on its type
        if slack_event.get('subtype') == 'file_share':
            handle_file_share_event(slack_event, response_channel, thread_ts, thread_messages)
        elif 'text' in slack_event:
            handle_text_event(slack_event, response_channel, thread_ts, thread_messages)
        else:
            logger.info("no_content_to_process")
            return {'statusCode': 200, 'body': 'No content to process'}
            
        return {'statusCode': 200, 'body': 'Event processed successfully'}
        
    except Exception as e:
        logger.error("error_processing_event", error=str(e), exc_info=True)
        return {'statusCode': 500, 'body': f'Error processing event: {str(e)}'}


def handle_interactive_message(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle interactive message callbacks."""
    try:
        # Parse the form data
        body = event.get('body', '')
        payload = json.loads(body.split('payload=')[1])
        
        # Handle the interaction
        interactive_handler.handle_interaction(payload)
        
        return {'statusCode': 200, 'body': ''}
    except Exception as e:
        logger.error("error_handling_interaction", error=str(e))
        return {'statusCode': 500, 'body': f'Error handling interaction: {str(e)}'}


def should_process_event(thread_messages: list, slack_event: Dict[str, Any]) -> bool:
    """Determine if we should process this event."""
    # Check if latest message is from bot
    if thread_messages and thread_messages[-1].get('user') == slack_client.bot_user_id:
        logger.info("latest_message_from_bot")
        return False
        
    # Check for stop word
    if any(settings.stop_word in msg.get('text', '').lower() for msg in thread_messages):
        logger.info("stop_word_detected")
        return False
        
    return True


def respond_to_challenge(challenge: str) -> Dict[str, Any]:
    """Respond to Slack's URL verification challenge."""
    return {
        'statusCode': 200,
        'body': json.dumps({'challenge': challenge}),
        'headers': {'Content-Type': 'application/json'}
    }


def handle_file_share_event(slack_event: Dict[str, Any], channel: str, 
                          thread_ts: str, thread_messages: list) -> None:
    """Handle file share events."""
    logger.info("processing_file_share_event")
    user_content = slack_event.get('text', '')
    
    for file in slack_event.get('files', []):
        try:
            # Check file type and size
            if file['mimetype'] not in settings.allowed_file_types:
                logger.info("unsupported_file_type", mimetype=file['mimetype'])
                slack_client.post_message(channel, "Unsupported file type.", thread_ts)
                continue
                
            if file['size'] > settings.max_file_size:
                logger.info("file_too_large", size=file['size'])
                slack_client.post_message(channel, "File is too large.", thread_ts)
                continue
            
            file_data = slack_client.download_file(file['url_private'])
            file_path = '/tmp/uploaded_file'
            
            with open(file_path, 'wb') as f:
                f.write(file_data)
                
            if file['mimetype'].startswith('image/'):
                analysis = openai_client.analyze_image(file_path, user_content)
                slack_client.post_message(channel, analysis, thread_ts)
            elif file['mimetype'] == 'text/plain':
                with open(file_path, 'r') as f:
                    content = f.read()
                if 'code' in user_content.lower():
                    # Create code analysis modal
                    trigger_id = slack_event.get('trigger_id')
                    if trigger_id:
                        interactive_handler.create_code_analysis_modal(trigger_id, content)
                    else:
                        analysis = openai_client.analyze_code(content, 'review')
                        slack_client.post_message(channel, analysis, thread_ts)
                else:
                    summary = openai_client.summarize_text(content)
                    slack_client.post_message(channel, summary, thread_ts)
            else:
                logger.info("unsupported_file_type", mimetype=file['mimetype'])
                
        except Exception as e:
            logger.error("error_processing_file", error=str(e))
            slack_client.post_message(channel, "Failed to process the file.", thread_ts)


def handle_text_event(slack_event: Dict[str, Any], channel: str, 
                     thread_ts: str, thread_messages: list) -> None:
    """Handle text events."""
    text_content = slack_event['text'].lower()
    
    # Check for commands
    command = next((cmd for cmd in settings.text_commands.values() 
                   if cmd in text_content), None)
                   
    if command:
        handle_command(command, text_content, channel, thread_ts, thread_messages, slack_event)
    else:
        # Generate regular response
        response = openai_client.generate_text_response(text_content, channel, thread_ts)
        slack_client.post_message(channel, response, thread_ts)


def handle_command(command: str, text_content: str, channel: str, 
                  thread_ts: str, thread_messages: list, slack_event: Dict[str, Any]) -> None:
    """Handle bot commands."""
    description = text_content.split(command, 1)[1].strip()
    
    if command == settings.text_commands["generate_image"]:
        # Create image generation modal
        trigger_id = slack_event.get('trigger_id')
        if trigger_id and settings.interactive.enabled:
            interactive_handler.create_image_generation_modal(trigger_id)
        else:
            image_data = openai_client.generate_image(description)
            if image_data:
                slack_client.post_image(
                    channel, 
                    image_data, 
                    thread_ts,
                    settings.image_generation.initial_comment
                )
                
    elif command == settings.text_commands["generate_diffusion_image"]:
        image_data = openai_client.generate_stability_image(
            description, 
            stability_api_key,
            style_preset="cinematic"
        )
        if image_data:
            slack_client.post_image(
                channel,
                image_data,
                thread_ts,
                settings.diffusion_image_generation.initial_comment
            )
            
    elif command == settings.text_commands["create_poll"]:
        # Parse poll options
        try:
            question, *options = description.split('\n')
            if len(options) < 2:
                raise ValueError("Poll must have at least 2 options")
            interactive_handler.create_poll(channel, question, options, thread_ts)
        except Exception as e:
            logger.error("error_creating_poll", error=str(e))
            slack_client.post_message(
                channel,
                "Failed to create poll. Please provide a question and at least 2 options, each on a new line.",
                thread_ts
            )
            
    elif command == settings.text_commands["get_weather"]:
        # Weather information will be handled by function calling
        response = openai_client.generate_text_response(
            f"What's the weather like in {description}?",
            channel,
            thread_ts
        )
        slack_client.post_message(channel, response, thread_ts)
        
    elif command == settings.text_commands["summarize"]:
        summary = openai_client.summarize_text(description)
        slack_client.post_message(channel, summary, thread_ts)

    elif command == settings.text_commands["get_docs"]:
        # Handle Context7 documentation request
        try:
            # Parse library and optional topic
            parts = description.split(" ", 1)
            library_id = parts[0]
            topic = parts[1] if len(parts) > 1 else None
            
            # Get documentation asynchronously
            docs = asyncio.run(mcp_handler.get_library_docs(library_id, topic))
            
            # Format and send response
            response = f"📚 Documentation for {library_id}:\n\n{docs.get('content', 'No documentation found.')}"
            slack_client.post_message(channel, response, thread_ts)
            
        except Exception as e:
            logger.error("error_getting_docs", error=str(e))
            slack_client.post_message(
                channel,
                f"Failed to get documentation. Error: {str(e)}",
                thread_ts
            )
            
    elif command == settings.text_commands["think_about"]:
        # Handle Sequential Thinking request
        try:
            # Use predefined thinking steps
            steps = settings.mcp.sequential_thinking_steps
            
            # Get thinking process asynchronously
            result = asyncio.run(mcp_handler.sequential_thinking(description, steps))
            
            # Format and send response
            response = "🤔 Thinking Process:\n\n"
            for step, content in result.get("steps", {}).items():
                response += f"*{step.replace('_', ' ').title()}*:\n{content}\n\n"
            
            slack_client.post_message(channel, response, thread_ts)
            
        except Exception as e:
            logger.error("error_in_thinking", error=str(e))
            slack_client.post_message(
                channel,
                f"Failed to process thinking request. Error: {str(e)}",
                thread_ts
            )
            
    elif command == settings.text_commands["analyze_with_smithery"]:
        # Handle Smithery AI code analysis
        try:
            # Parse analysis type and code
            parts = description.split("\n", 1)
            if len(parts) != 2:
                raise ValueError("Please provide analysis type and code separated by a newline")
                
            analysis_type = parts[0].strip()
            code = parts[1].strip()
            
            if analysis_type not in settings.mcp.smithery_analysis_types:
                raise ValueError(f"Invalid analysis type. Choose from: {', '.join(settings.mcp.smithery_analysis_types)}")
            
            # Get analysis asynchronously
            result = asyncio.run(mcp_handler.analyze_code_with_smithery(code, analysis_type))
            
            # Format and send response
            response = f"🔍 {analysis_type.replace('_', ' ').title()} Analysis:\n\n{result.get('analysis', 'No analysis available.')}"
            slack_client.post_message(channel, response, thread_ts)
            
        except Exception as e:
            logger.error("error_in_smithery_analysis", error=str(e))
            slack_client.post_message(
                channel,
                f"Failed to analyze code. Error: {str(e)}",
                thread_ts
            )

def cleanup():
    """Clean up resources before Lambda shutdown."""
    mcp_handler.cleanup()

# Register cleanup handler
import atexit
atexit.register(cleanup)
