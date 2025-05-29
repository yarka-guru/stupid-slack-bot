import json
import logging
import subprocess
import asyncio
from typing import Dict, Any, Optional, List, Union
from pathlib import Path
from functools import lru_cache
from cachetools import TTLCache
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from ..config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class MCPError(Exception):
    """Base exception for MCP-related errors."""
    pass

class MCPProcessError(MCPError):
    """Exception raised when MCP process fails."""
    pass

class MCPTimeoutError(MCPError):
    """Exception raised when MCP operation times out."""
    pass

class MCPHandler:
    """Handler for Model Context Protocol (MCP) integrations."""
    
    def __init__(self):
        self.context7_process = None
        self.inspector_process = None
        self.smithery_process = None
        self.sequential_process = None
        self._setup_caches()
        self._setup_mcp_servers()

    def _setup_caches(self):
        """Initialize caches for MCP operations."""
        self.docs_cache = TTLCache(
            maxsize=settings.mcp.cache_size,
            ttl=settings.mcp.cache_ttl
        )
        self.analysis_cache = TTLCache(
            maxsize=settings.mcp.cache_size,
            ttl=settings.mcp.cache_ttl
        )
        self.thinking_cache = TTLCache(
            maxsize=settings.mcp.cache_size,
            ttl=settings.mcp.cache_ttl
        )

    def _setup_mcp_servers(self):
        """Initialize MCP servers with proper error handling."""
        try:
            # Start Context7 MCP server
            self.context7_process = subprocess.Popen(
                ["npx", "-y", "@upstash/context7-mcp"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Start MCP Inspector for debugging
            self.inspector_process = subprocess.Popen(
                ["npx", "-y", "@modelcontextprotocol/inspector"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Start Smithery AI MCP server
            self.smithery_process = subprocess.Popen(
                ["npx", "-y", "@smithery-ai/mcp-server"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Start Sequential Thinking MCP
            self.sequential_process = subprocess.Popen(
                ["npx", "-y", "@sequentialthinking/mcp"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Verify server health
            self._verify_server_health()
            logger.info("MCP servers started successfully")
            
        except Exception as e:
            logger.error(f"Error starting MCP servers: {str(e)}")
            self.cleanup()
            raise MCPProcessError(f"Failed to start MCP servers: {str(e)}")

    def _verify_server_health(self):
        """Verify that all MCP servers are running properly."""
        for process, name in [
            (self.context7_process, "Context7"),
            (self.inspector_process, "Inspector"),
            (self.smithery_process, "Smithery"),
            (self.sequential_process, "Sequential")
        ]:
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                raise MCPProcessError(
                    f"{name} MCP server failed to start. "
                    f"Exit code: {process.returncode}, "
                    f"Error: {stderr}"
                )

    @retry(
        stop=stop_after_attempt(settings.mcp.max_retries),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((MCPError, asyncio.TimeoutError))
    )
    async def get_library_docs(self, library_id: str, topic: Optional[str] = None) -> Dict[str, Any]:
        """Get library documentation using Context7 with caching."""
        cache_key = f"{library_id}:{topic or 'all'}"
        
        # Check cache first
        if cache_key in self.docs_cache:
            logger.info(f"Cache hit for library docs: {cache_key}")
            return self.docs_cache[cache_key]
            
        try:
            cmd = ["npx", "-y", "@upstash/context7-mcp", "get-library-docs"]
            if topic:
                cmd.extend(["--topic", topic])
            cmd.append(library_id)
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=settings.mcp.timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                raise MCPTimeoutError(f"Timeout getting library docs for {library_id}")
            
            if process.returncode != 0:
                raise MCPError(f"Error getting library docs: {stderr.decode()}")
                
            result = json.loads(stdout.decode())
            
            # Cache the result
            self.docs_cache[cache_key] = result
            return result
            
        except Exception as e:
            logger.error(f"Error in get_library_docs: {str(e)}")
            raise MCPError(f"Failed to get library docs: {str(e)}")

    @retry(
        stop=stop_after_attempt(settings.mcp.max_retries),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((MCPError, asyncio.TimeoutError))
    )
    async def analyze_code_with_smithery(
        self, 
        code: str, 
        analysis_type: str,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Analyze code using Smithery AI MCP with caching."""
        if analysis_type not in settings.mcp.smithery_analysis_types:
            raise ValueError(f"Invalid analysis type. Choose from: {settings.mcp.smithery_analysis_types}")
            
        cache_key = f"{analysis_type}:{hash(code)}"
        
        # Check cache first
        if cache_key in self.analysis_cache:
            logger.info(f"Cache hit for code analysis: {cache_key}")
            return self.analysis_cache[cache_key]
            
        try:
            cmd = [
                "npx", "-y", "@smithery-ai/mcp-server",
                "analyze-code",
                "--type", analysis_type,
                "--code", code
            ]
            
            if options:
                cmd.extend(["--options", json.dumps(options)])
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=settings.mcp.timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                raise MCPTimeoutError(f"Timeout analyzing code with {analysis_type}")
            
            if process.returncode != 0:
                raise MCPError(f"Error analyzing code: {stderr.decode()}")
                
            result = json.loads(stdout.decode())
            
            # Cache the result
            self.analysis_cache[cache_key] = result
            return result
            
        except Exception as e:
            logger.error(f"Error in analyze_code_with_smithery: {str(e)}")
            raise MCPError(f"Failed to analyze code: {str(e)}")

    @retry(
        stop=stop_after_attempt(settings.mcp.max_retries),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((MCPError, asyncio.TimeoutError))
    )
    async def sequential_thinking(
        self, 
        prompt: str, 
        steps: Optional[List[str]] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Use Sequential Thinking MCP for complex reasoning with caching."""
        steps = steps or settings.mcp.sequential_thinking_steps
        cache_key = f"{hash(prompt)}:{hash(str(steps))}"
        
        # Check cache first
        if cache_key in self.thinking_cache:
            logger.info(f"Cache hit for sequential thinking: {cache_key}")
            return self.thinking_cache[cache_key]
            
        try:
            cmd = [
                "npx", "-y", "@sequentialthinking/mcp",
                "think",
                "--prompt", prompt,
                "--steps", json.dumps(steps)
            ]
            
            if options:
                cmd.extend(["--options", json.dumps(options)])
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=settings.mcp.timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                raise MCPTimeoutError("Timeout in sequential thinking")
            
            if process.returncode != 0:
                raise MCPError(f"Error in sequential thinking: {stderr.decode()}")
                
            result = json.loads(stdout.decode())
            
            # Cache the result
            self.thinking_cache[cache_key] = result
            return result
            
        except Exception as e:
            logger.error(f"Error in sequential_thinking: {str(e)}")
            raise MCPError(f"Failed to process thinking request: {str(e)}")

    async def cleanup(self):
        """Clean up MCP server processes asynchronously."""
        for process, name in [
            (self.context7_process, "Context7"),
            (self.inspector_process, "Inspector"),
            (self.smithery_process, "Smithery"),
            (self.sequential_process, "Sequential")
        ]:
            if process:
                try:
                    process.terminate()
                    try:
                        await asyncio.wait_for(
                            asyncio.create_subprocess_exec(
                                "pkill", "-f", name.lower()
                            ).communicate(),
                            timeout=5
                        )
                    except asyncio.TimeoutError:
                        if process.poll() is None:
                            process.kill()
                except Exception as e:
                    logger.error(f"Error terminating {name} MCP process: {str(e)}")

    def __del__(self):
        """Destructor to ensure cleanup."""
        asyncio.run(self.cleanup()) 