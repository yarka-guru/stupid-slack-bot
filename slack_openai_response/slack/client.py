import logging
from typing import List, Dict, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from tenacity import retry, stop_after_attempt, wait_exponential
from ..config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class SlackClient:
    def __init__(self, token: str):
        self.client = WebClient(token=token)
        self.bot_user_id = self._get_bot_user_id()

    def _get_bot_user_id(self) -> str:
        try:
            return self.client.auth_test()["user_id"]
        except SlackApiError as e:
            logger.error(f"Failed to get bot user ID: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def get_thread_messages(self, channel: str, thread_ts: str) -> List[Dict]:
        """Get all messages in a thread with retry logic."""
        try:
            messages = []
            cursor = None
            
            while True:
                response = self.client.conversations_replies(
                    channel=channel,
                    ts=thread_ts,
                    cursor=cursor,
                    inclusive=True,
                    limit=100
                )
                
                messages.extend(response.get('messages', []))
                
                if not response.get('has_more'):
                    break
                    
                cursor = response['response_metadata']['next_cursor']
            
            return messages
        except SlackApiError as e:
            logger.error(f"Error fetching thread messages: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def post_message(self, channel: str, message: str, thread_ts: Optional[str] = None) -> Dict:
        """Post a message to a channel with retry logic."""
        try:
            return self.client.chat_postMessage(
                channel=channel,
                text=message,
                thread_ts=thread_ts
            )
        except SlackApiError as e:
            logger.error(f"Error posting message: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def post_image(self, channel: str, image_data: bytes, thread_ts: Optional[str], 
                  initial_comment: str) -> Dict:
        """Post an image to a channel with retry logic."""
        try:
            return self.client.files_upload_v2(
                channel=channel,
                file=image_data,
                thread_ts=thread_ts,
                initial_comment=initial_comment
            )
        except SlackApiError as e:
            logger.error(f"Error posting image: {str(e)}")
            raise

    def is_bot_message(self, user_id: str) -> bool:
        """Check if a message is from the bot."""
        return user_id == self.bot_user_id

    def download_file(self, file_url: str) -> bytes:
        """Download a file from Slack with retry logic."""
        try:
            response = self.client.web_client.get(
                file_url,
                headers={'Authorization': f'Bearer {self.client.token}'}
            )
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Error downloading file: {str(e)}")
            raise 