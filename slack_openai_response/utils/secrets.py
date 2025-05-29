import json
import base64
import logging
from typing import Dict, Any
import boto3
from botocore.exceptions import ClientError
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class SecretsManager:
    def __init__(self):
        self.client = boto3.client('secretsmanager')

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def get_secret(self, secret_name: str) -> Dict[str, Any]:
        """
        Retrieve a secret from AWS Secrets Manager with retry logic.
        
        Args:
            secret_name: The name of the secret to retrieve
            
        Returns:
            Dict containing the secret values
            
        Raises:
            ClientError: If the secret cannot be retrieved
            ValueError: If the secret value is invalid
        """
        try:
            response = self.client.get_secret_value(SecretId=secret_name)
            
            if 'SecretString' in response:
                secret = json.loads(response['SecretString'])
            elif 'SecretBinary' in response:
                secret = json.loads(base64.b64decode(response['SecretBinary']))
            else:
                raise ValueError(f"No secret value found for {secret_name}")
            
            if not secret:
                raise ValueError(f"Empty secret value for {secret_name}")
                
            return secret
            
        except ClientError as e:
            logger.error(f"Unable to retrieve secret {secret_name}: {str(e)}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in secret {secret_name}: {str(e)}")
            raise ValueError(f"Invalid JSON in secret {secret_name}")
        except Exception as e:
            logger.error(f"Unexpected error retrieving secret {secret_name}: {str(e)}")
            raise 