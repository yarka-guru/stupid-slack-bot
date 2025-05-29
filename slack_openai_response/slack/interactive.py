import json
import logging
from typing import Dict, Any, List, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from tenacity import retry, stop_after_attempt, wait_exponential
from ..config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class InteractiveHandler:
    def __init__(self, client: WebClient):
        self.client = client

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def create_poll(self, channel: str, question: str, options: List[str], 
                   thread_ts: Optional[str] = None) -> Dict[str, Any]:
        """Create an interactive poll message."""
        try:
            blocks = [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*{question}*"
                    }
                },
                {"type": "divider"}
            ]

            # Add option buttons
            for i, option in enumerate(options):
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{option}"
                    },
                    "accessory": {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Vote",
                            "emoji": True
                        },
                        "value": f"vote_{i}",
                        "action_id": f"vote_{i}"
                    }
                })

            return self.client.chat_postMessage(
                channel=channel,
                blocks=blocks,
                thread_ts=thread_ts
            )
        except SlackApiError as e:
            logger.error(f"Error creating poll: {str(e)}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def open_modal(self, trigger_id: str, title: str, blocks: List[Dict[str, Any]], 
                  callback_id: str) -> Dict[str, Any]:
        """Open a modal dialog."""
        try:
            return self.client.views_open(
                trigger_id=trigger_id,
                view={
                    "type": "modal",
                    "callback_id": callback_id,
                    "title": {
                        "type": "plain_text",
                        "text": title
                    },
                    "submit": {
                        "type": "plain_text",
                        "text": settings.interactive.modal_submit_text
                    },
                    "close": {
                        "type": "plain_text",
                        "text": settings.interactive.modal_close_text
                    },
                    "blocks": blocks
                }
            )
        except SlackApiError as e:
            logger.error(f"Error opening modal: {str(e)}")
            raise

    def create_code_analysis_modal(self, trigger_id: str, code: str) -> Dict[str, Any]:
        """Create a modal for code analysis."""
        blocks = [
            {
                "type": "input",
                "block_id": "code_input",
                "element": {
                    "type": "plain_text_input",
                    "multiline": True,
                    "initial_value": code,
                    "action_id": "code"
                },
                "label": {
                    "type": "plain_text",
                    "text": "Code to analyze"
                }
            },
            {
                "type": "input",
                "block_id": "analysis_type",
                "element": {
                    "type": "static_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Select analysis type"
                    },
                    "options": [
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "Code Review"
                            },
                            "value": "review"
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "Security Analysis"
                            },
                            "value": "security"
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "Performance Analysis"
                            },
                            "value": "performance"
                        }
                    ],
                    "action_id": "analysis_type"
                },
                "label": {
                    "type": "plain_text",
                    "text": "Analysis Type"
                }
            }
        ]

        return self.open_modal(
            trigger_id=trigger_id,
            title="Code Analysis",
            blocks=blocks,
            callback_id="code_analysis"
        )

    def create_image_generation_modal(self, trigger_id: str) -> Dict[str, Any]:
        """Create a modal for image generation."""
        blocks = [
            {
                "type": "input",
                "block_id": "prompt",
                "element": {
                    "type": "plain_text_input",
                    "multiline": True,
                    "action_id": "prompt"
                },
                "label": {
                    "type": "plain_text",
                    "text": "Image Description"
                }
            },
            {
                "type": "input",
                "block_id": "style",
                "element": {
                    "type": "static_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Select style"
                    },
                    "options": [
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "Vivid"
                            },
                            "value": "vivid"
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "Natural"
                            },
                            "value": "natural"
                        }
                    ],
                    "action_id": "style"
                },
                "label": {
                    "type": "plain_text",
                    "text": "Style"
                }
            },
            {
                "type": "input",
                "block_id": "size",
                "element": {
                    "type": "static_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Select size"
                    },
                    "options": [
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "1024x1024"
                            },
                            "value": "1024x1024"
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "1792x1024"
                            },
                            "value": "1792x1024"
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "1024x1792"
                            },
                            "value": "1024x1792"
                        }
                    ],
                    "action_id": "size"
                },
                "label": {
                    "type": "plain_text",
                    "text": "Size"
                }
            }
        ]

        return self.open_modal(
            trigger_id=trigger_id,
            title="Generate Image",
            blocks=blocks,
            callback_id="image_generation"
        )

    def handle_interaction(self, payload: Dict[str, Any]) -> None:
        """Handle interactive message callbacks."""
        try:
            if payload["type"] == "block_actions":
                # Handle button clicks
                action = payload["actions"][0]
                if action["action_id"].startswith("vote_"):
                    self._handle_poll_vote(payload, action)
                    
            elif payload["type"] == "view_submission":
                # Handle modal submissions
                callback_id = payload["view"]["callback_id"]
                if callback_id == "code_analysis":
                    self._handle_code_analysis_submission(payload)
                elif callback_id == "image_generation":
                    self._handle_image_generation_submission(payload)
                    
        except Exception as e:
            logger.error(f"Error handling interaction: {str(e)}")
            raise

    def _handle_poll_vote(self, payload: Dict[str, Any], action: Dict[str, Any]) -> None:
        """Handle poll vote button clicks."""
        try:
            # Update the message to show the vote
            original_message = payload["message"]
            user = payload["user"]["id"]
            option_index = int(action["action_id"].split("_")[1])
            
            # Add or update the user's vote
            votes = original_message.get("metadata", {}).get("votes", {})
            votes[user] = option_index
            
            # Update the message blocks to show vote counts
            blocks = original_message["blocks"]
            for i, block in enumerate(blocks):
                if block.get("type") == "section" and "accessory" in block:
                    vote_count = sum(1 for v in votes.values() if v == i - 2)  # -2 for header blocks
                    block["text"]["text"] = f"{block['text']['text']} ({vote_count} votes)"
            
            self.client.chat_update(
                channel=payload["channel"]["id"],
                ts=original_message["ts"],
                blocks=blocks,
                metadata={"votes": votes}
            )
            
        except Exception as e:
            logger.error(f"Error handling poll vote: {str(e)}")
            raise

    def _handle_code_analysis_submission(self, payload: Dict[str, Any]) -> None:
        """Handle code analysis modal submission."""
        # This will be implemented in the OpenAI client
        pass

    def _handle_image_generation_submission(self, payload: Dict[str, Any]) -> None:
        """Handle image generation modal submission."""
        # This will be implemented in the OpenAI client
        pass 