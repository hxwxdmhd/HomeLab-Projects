"""
NoxPanel AI Integration Suite - Middleware Service
FastAPI-based middleware for context management and AI integration.
"""

from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional
from datetime import datetime
import logging
import uuid
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="NoxPanel AI Integration Suite - Middleware",
    description="Middleware service for context management and AI integration",
    version="1.0.0",
    openapi_url="/api/v1/openapi.json"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security configuration
API_KEY_NAME = "X-API-Key"
API_KEY = os.getenv("NOXPANEL_API_KEY", "dev-api-key-change-in-production")

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

# In-memory storage for context (replace with proper database in production)
context_store: Dict[str, Dict[str, Any]] = {}

# Data models
class ContextData(BaseModel):
    session_id: str
    content: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None

class ContextResponse(BaseModel):
    session_id: str
    content: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime
    success: bool = True

class ErrorResponse(BaseModel):
    error: str
    message: str
    timestamp: datetime

# Security dependency
async def get_api_key(api_key: str = Security(api_key_header)):
    """Validate API key for authentication."""
    if api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    return api_key

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now()}

# Context management endpoints
@app.post("/context/push", response_model=ContextResponse)
async def push_context(
    context_data: ContextData,
    api_key: str = Depends(get_api_key)
):
    """
    Store context data for a session.
    
    Args:
        context_data: The context data to store
        api_key: API key for authentication
        
    Returns:
        ContextResponse with confirmation
    """
    try:
        # Generate unique context ID if not provided
        if not context_data.session_id:
            context_data.session_id = str(uuid.uuid4())
        
        # Store context with timestamp
        context_store[context_data.session_id] = {
            "content": context_data.content,
            "metadata": context_data.metadata or {},
            "timestamp": datetime.now(),
            "last_accessed": datetime.now()
        }
        
        logger.info(f"Context stored for session: {context_data.session_id}")
        
        return ContextResponse(
            session_id=context_data.session_id,
            content=context_data.content,
            metadata=context_data.metadata,
            timestamp=datetime.now(),
            success=True
        )
        
    except Exception as e:
        logger.error(f"Error storing context: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to store context data"
        )

@app.get("/context/pull/{session_id}", response_model=ContextResponse)
async def pull_context(
    session_id: str,
    api_key: str = Depends(get_api_key)
):
    """
    Retrieve context data for a session.
    
    Args:
        session_id: The session ID to retrieve context for
        api_key: API key for authentication
        
    Returns:
        ContextResponse with the stored context
    """
    try:
        if session_id not in context_store:
            raise HTTPException(
                status_code=404,
                detail="Session not found"
            )
        
        context = context_store[session_id]
        
        # Update last accessed time
        context["last_accessed"] = datetime.now()
        
        logger.info(f"Context retrieved for session: {session_id}")
        
        return ContextResponse(
            session_id=session_id,
            content=context["content"],
            metadata=context["metadata"],
            timestamp=context["timestamp"],
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving context: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve context data"
        )

@app.get("/context/sessions")
async def list_sessions(api_key: str = Depends(get_api_key)):
    """
    List all active sessions.
    
    Args:
        api_key: API key for authentication
        
    Returns:
        List of active session IDs with metadata
    """
    try:
        sessions = []
        for session_id, context in context_store.items():
            sessions.append({
                "session_id": session_id,
                "timestamp": context["timestamp"],
                "last_accessed": context["last_accessed"],
                "has_metadata": bool(context["metadata"])
            })
        
        return {"sessions": sessions, "count": len(sessions)}
        
    except Exception as e:
        logger.error(f"Error listing sessions: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to list sessions"
        )

@app.delete("/context/{session_id}")
async def delete_context(
    session_id: str,
    api_key: str = Depends(get_api_key)
):
    """
    Delete context data for a session.
    
    Args:
        session_id: The session ID to delete
        api_key: API key for authentication
        
    Returns:
        Confirmation of deletion
    """
    try:
        if session_id not in context_store:
            raise HTTPException(
                status_code=404,
                detail="Session not found"
            )
        
        del context_store[session_id]
        logger.info(f"Context deleted for session: {session_id}")
        
        return {"message": "Context deleted successfully", "session_id": session_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting context: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to delete context data"
        )

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions."""
    from fastapi.responses import JSONResponse
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "message": f"HTTP {exc.status_code}: {exc.detail}",
            "timestamp": datetime.now().isoformat()
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)