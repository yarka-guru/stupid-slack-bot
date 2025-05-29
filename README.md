# AI-Powered Slack Bot with OpenAI, Stability AI, and MCP Integration

## Description

A sophisticated serverless Slack bot that combines the power of OpenAI's GPT-4 Turbo, DALL-E 3, Stability AI's SD3 Turbo, and various Model Context Protocol (MCP) integrations to provide an engaging and interactive experience in your Slack workspace. The bot features advanced conversation management, interactive polls, code analysis, image generation, and enhanced documentation capabilities.

## Features

### 🤖 Conversation & Text Processing
- **Smart Conversations**: Powered by GPT-4 Turbo with context-aware responses
- **Function Calling**: Built-in support for weather information and other functions
- **Text Summarization**: Condense long text into concise summaries
- **Conversation History**: Maintains context within threads for coherent discussions
- **Stop Word Support**: Use "завали!" to stop the bot in any thread

### 🎨 Image Generation & Analysis
- **DALL-E 3 Integration**: Generate high-quality images with style options
  - Multiple size options (1024x1024, 1792x1024, 1024x1792)
  - Style presets (vivid, natural)
  - Quality settings (standard, HD)
- **Stability AI SD3 Turbo**: Alternative image generation with:
  - Style presets (cinematic, anime, photographic)
  - Negative prompts
  - Custom aspect ratios
- **Image Analysis**: Analyze images using GPT-4 Vision
  - Detailed visual descriptions
  - Object recognition
  - Scene understanding

### 💻 Code Analysis
- **Interactive Code Review**: Submit code for analysis through modals
- **Multiple Analysis Types**:
  - Code Review: Best practices and improvements
  - Security Analysis: Vulnerability detection
  - Performance Analysis: Optimization suggestions

### 📊 Interactive Features
- **Polls**: Create and manage interactive polls
  - Multiple choice options
  - Real-time vote counting
  - Thread-based discussions
- **Modals**: User-friendly interfaces for:
  - Image generation with style/size options
  - Code analysis with type selection
  - Custom form submissions

### 📁 File Handling
- **Supported File Types**:
  - Images (JPEG, PNG, GIF)
  - Text files
  - JSON files
- **File Analysis**:
  - Image analysis with GPT-4 Vision
  - Text summarization
  - Code analysis
- **Size Limits**: Configurable file size restrictions

### 🔒 Security & Reliability
- **AWS Secrets Manager**: Secure storage of API keys
- **Rate Limiting**: Configurable request limits
- **Error Handling**: Comprehensive error management
- **Retry Logic**: Automatic retries for API calls
- **Structured Logging**: Detailed logging for debugging

### 🔍 MCP Integrations
- **Context7 Documentation**: Access up-to-date library documentation
  - Real-time documentation retrieval
  - Topic-specific documentation
  - Caching for improved performance
- **Smithery AI Analysis**: Advanced code analysis capabilities
  - Security analysis
  - Performance optimization
  - Best practices review
- **Sequential Thinking**: Complex problem-solving with step-by-step reasoning
  - Structured thinking process
  - Multiple analysis steps
  - Detailed reasoning chains

## Commands

### Text Commands
- `згенеруй зображення: [description]` - Generate image with DALL-E 3
- `generate image: [description]` - Generate image with Stability AI
- `analyze code: [code]` - Analyze code (opens modal)
- `weather in [location]` - Get weather information
- `create poll: [question]` - Create a poll (new line for each option)
- `summarize: [text]` - Summarize text

### MCP Commands
- `get docs [library_id] [topic]` - Get library documentation using Context7
  - Example: `get docs /react/hooks useState`
  - Example: `get docs /python/fastapi routing`
- `think about [problem]` - Use Sequential Thinking for complex problem-solving
  - Example: `think about How to implement a scalable microservices architecture?`
  - Example: `think about What's the best way to optimize this database query?`
- `analyze with smithery [type]` - Analyze code using Smithery AI
  - Types: security, performance, best_practices
  - Example: 
    ```
    analyze with smithery security
    def process_user_input(user_input):
        return eval(user_input)  # Dangerous!
    ```

## Technical Details

### AWS Infrastructure
- **Lambda**: Serverless function execution
- **Secrets Manager**: Secure credential storage
- **DynamoDB**: State management
- **CloudWatch**: Logging and monitoring

### API Integrations
- **Slack API**: Event handling and message posting
- **OpenAI API**: GPT-4, DALL-E 3, Vision
- **Stability AI API**: SD3 Turbo image generation
- **Context7 MCP**: Library documentation
- **Smithery AI MCP**: Code analysis
- **Sequential Thinking MCP**: Complex reasoning

### Security
- OAuth 2.0 authentication
- API key rotation support
- Rate limiting
- File type validation
- Size restrictions

### MCP Configuration
```bash
# MCP Settings
MCP_ENABLED=true
CONTEXT7_MIN_TOKENS=10000
LIBRARY_DOCS_CACHE_TTL=3600
MAX_CONCURRENT_REQUESTS=5
MCP_TIMEOUT=30
```

## Installation

### Step 1: Create AWS Secrets

Store Slack Bot Token, OpenAI API Key, and Stability AI API Key securely in AWS Secrets Manager:

```bash
aws secretsmanager create-secret --name SlackBotToken --secret-string '{"SLACK_BOT_TOKEN":"your_slack_bot_token"}'
aws secretsmanager create-secret --name OpenAIApiKey --secret-string '{"OPENAI_API_KEY":"your_openai_api_key"}'
aws secretsmanager create-secret --name StabilityApiKey --secret-string '{"STABILITY_API_KEY":"your_stability_api_key"}'
```

### Step 2: Slack App and Permissions

1. **Create a Slack App**:
   - Go to the [Slack API Apps](https://api.slack.com/apps) page.
   - Click "Create New App" and follow the prompts.

2. **Configure OAuth Scopes**:
   - Under **OAuth & Permissions**, add the following OAuth scopes under **Bot Token Scopes**:
     - `app_mentions:read`
     - `channels:history`
     - `channels:read`
     - `chat:write`
     - `chat:write.public`
     - `commands`
     - `files:read`
     - `files:write`
     - `groups:history`
     - `im:history`
     - `incoming-webhook`
     - `mpim:history`

3. **Event Subscriptions**:
   - Enable **Event Subscriptions** and add the following **Bot Events**:
     - `message.channels`
     - `message.groups`
     - `message.im`
     - `message.mpim`

4. **Install the App**:
   - Install the app to your workspace and copy the OAuth access token.

### Step 3: Deploy with AWS SAM

Deploy the application using AWS SAM CLI:

```bash
sam build
sam deploy --guided
```

Follow the prompts to configure your stack name, AWS region, and parameter overrides for `SlackBotTokenSecretName`, `OpenAIApiKeySecretName`, and `StabilityApiKeySecretName`.

### Step 4: Connect Slack App to AWS

Set the following environment variables in the AWS Lambda configuration:

- `SLACK_BOT_TOKEN_SECRET_NAME` with the name of the secret containing the Slack Bot API Token.
- `OPENAI_API_KEY_SECRET_NAME` with the name of the secret containing the OpenAI API Key.
- `STABILITY_API_KEY_SECRET_NAME` with the name of the secret containing the Stability API Key.
- `DYNAMODB_TABLE_NAME` with the name of the DynamoDB table created.

### Step 5: API Endpoints

Upon deployment, AWS SAM will provide an API endpoint URL. Configure this URL in your Slack application settings under **Event Subscriptions**.

## Configuration

### Environment Variables
```bash
SLACK_BOT_TOKEN_SECRET_NAME=your_slack_token_secret
SLACK_SIGNING_SECRET_NAME=your_signing_secret
OPENAI_API_KEY_SECRET_NAME=your_openai_key_secret
STABILITY_API_KEY_SECRET_NAME=your_stability_key_secret
```

### Slack App Configuration
Required OAuth Scopes:
- `app_mentions:read`
- `channels:history`
- `channels:read`
- `chat:write`
- `chat:write.public`
- `commands`
- `files:read`
- `files:write`
- `groups:history`
- `im:history`
- `incoming-webhook`
- `mpim:history`
- `reactions:write`
- `users:read`

### Bot Events
- `message.channels`
- `message.groups`
- `message.im`
- `message.mpim`
- `app_mention`
- `reaction_added`

## Development

### Local Development
1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set up environment variables
4. Run tests: `pytest`
5. Deploy: `sam build && sam deploy`

### Testing
- Unit tests for each module
- Integration tests for API interactions
- End-to-end tests for Slack events

## Contributing
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License
MIT License - see LICENSE file for details

## Support
For issues and feature requests, please create an issue in the repository.
