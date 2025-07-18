"""
Test suite for NoxPanel AI Integration Suite - Middleware Service
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
from datetime import datetime
from main import app, context_store

client = TestClient(app)

# Test configuration
TEST_API_KEY = "dev-api-key-change-in-production"
HEADERS = {"X-API-Key": TEST_API_KEY}

class TestHealthCheck:
    """Test health check endpoint."""
    
    def test_health_check(self):
        """Test health check endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data

class TestAuthentication:
    """Test API key authentication."""
    
    def test_missing_api_key(self):
        """Test that missing API key returns 403."""
        response = client.post("/context/push", json={
            "session_id": "test-session",
            "content": {"key": "value"}
        })
        assert response.status_code == 403  # FastAPI security error for missing header
    
    def test_invalid_api_key(self):
        """Test that invalid API key returns 401."""
        response = client.post("/context/push", 
            json={
                "session_id": "test-session",
                "content": {"key": "value"}
            },
            headers={"X-API-Key": "invalid-key"}
        )
        assert response.status_code == 401
    
    def test_valid_api_key(self):
        """Test that valid API key allows access."""
        response = client.post("/context/push", 
            json={
                "session_id": "test-session",
                "content": {"key": "value"}
            },
            headers=HEADERS
        )
        assert response.status_code == 200

class TestContextPush:
    """Test context push endpoint."""
    
    def setup_method(self):
        """Clear context store before each test."""
        context_store.clear()
    
    def test_push_context_success(self):
        """Test successful context push."""
        test_data = {
            "session_id": "test-session-123",
            "content": {"code": "print('hello')", "language": "python"},
            "metadata": {"user": "test-user"}
        }
        
        response = client.post("/context/push", json=test_data, headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert data["session_id"] == "test-session-123"
        assert data["content"] == test_data["content"]
        assert data["metadata"] == test_data["metadata"]
        assert data["success"] is True
        assert "timestamp" in data
    
    def test_push_context_without_metadata(self):
        """Test context push without metadata."""
        test_data = {
            "session_id": "test-session-no-meta",
            "content": {"code": "console.log('hello')", "language": "javascript"}
        }
        
        response = client.post("/context/push", json=test_data, headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert data["session_id"] == "test-session-no-meta"
        assert data["content"] == test_data["content"]
        assert data["metadata"] is None
        assert data["success"] is True
    
    def test_push_context_generates_session_id(self):
        """Test that empty session_id generates a new one."""
        test_data = {
            "session_id": "",
            "content": {"test": "data"}
        }
        
        response = client.post("/context/push", json=test_data, headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert data["session_id"] != ""
        assert len(data["session_id"]) > 0
        assert data["content"] == test_data["content"]

class TestContextPull:
    """Test context pull endpoint."""
    
    def setup_method(self):
        """Clear context store before each test."""
        context_store.clear()
    
    def test_pull_context_success(self):
        """Test successful context pull."""
        # First push some context
        test_data = {
            "session_id": "test-session-pull",
            "content": {"code": "def hello(): pass", "language": "python"},
            "metadata": {"user": "test-user"}
        }
        
        push_response = client.post("/context/push", json=test_data, headers=HEADERS)
        assert push_response.status_code == 200
        
        # Then pull it
        pull_response = client.get("/context/pull/test-session-pull", headers=HEADERS)
        assert pull_response.status_code == 200
        
        data = pull_response.json()
        assert data["session_id"] == "test-session-pull"
        assert data["content"] == test_data["content"]
        assert data["metadata"] == test_data["metadata"]
        assert data["success"] is True
    
    def test_pull_context_not_found(self):
        """Test pulling context for non-existent session."""
        response = client.get("/context/pull/non-existent-session", headers=HEADERS)
        assert response.status_code == 404
    
    def test_pull_context_without_api_key(self):
        """Test pulling context without API key."""
        response = client.get("/context/pull/test-session")
        assert response.status_code == 403

class TestContextSessions:
    """Test context sessions endpoint."""
    
    def setup_method(self):
        """Clear context store before each test."""
        context_store.clear()
    
    def test_list_empty_sessions(self):
        """Test listing sessions when none exist."""
        response = client.get("/context/sessions", headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert data["sessions"] == []
        assert data["count"] == 0
    
    def test_list_sessions_with_data(self):
        """Test listing sessions with stored data."""
        # Push some test contexts
        test_sessions = [
            {"session_id": "session-1", "content": {"test": "data1"}},
            {"session_id": "session-2", "content": {"test": "data2"}}
        ]
        
        for session in test_sessions:
            client.post("/context/push", json=session, headers=HEADERS)
        
        # List sessions
        response = client.get("/context/sessions", headers=HEADERS)
        assert response.status_code == 200
        
        data = response.json()
        assert data["count"] == 2
        assert len(data["sessions"]) == 2
        
        session_ids = [s["session_id"] for s in data["sessions"]]
        assert "session-1" in session_ids
        assert "session-2" in session_ids

class TestContextDelete:
    """Test context delete endpoint."""
    
    def setup_method(self):
        """Clear context store before each test."""
        context_store.clear()
    
    def test_delete_context_success(self):
        """Test successful context deletion."""
        # First push some context
        test_data = {
            "session_id": "test-session-delete",
            "content": {"code": "deleted_code", "language": "python"}
        }
        
        client.post("/context/push", json=test_data, headers=HEADERS)
        
        # Verify it exists
        pull_response = client.get("/context/pull/test-session-delete", headers=HEADERS)
        assert pull_response.status_code == 200
        
        # Delete it
        delete_response = client.delete("/context/test-session-delete", headers=HEADERS)
        assert delete_response.status_code == 200
        
        data = delete_response.json()
        assert data["message"] == "Context deleted successfully"
        assert data["session_id"] == "test-session-delete"
        
        # Verify it's gone
        pull_response = client.get("/context/pull/test-session-delete", headers=HEADERS)
        assert pull_response.status_code == 404
    
    def test_delete_context_not_found(self):
        """Test deleting non-existent context."""
        response = client.delete("/context/non-existent-session", headers=HEADERS)
        assert response.status_code == 404

class TestPerformance:
    """Test performance requirements."""
    
    def setup_method(self):
        """Clear context store before each test."""
        context_store.clear()
    
    def test_response_time_under_500ms(self):
        """Test that API response time is under 500ms."""
        import time
        
        test_data = {
            "session_id": "performance-test",
            "content": {"large_content": "x" * 1000},  # 1KB of data
        }
        
        # Test push endpoint
        start_time = time.time()
        response = client.post("/context/push", json=test_data, headers=HEADERS)
        push_time = time.time() - start_time
        
        assert response.status_code == 200
        assert push_time < 0.5  # Under 500ms
        
        # Test pull endpoint
        start_time = time.time()
        response = client.get("/context/pull/performance-test", headers=HEADERS)
        pull_time = time.time() - start_time
        
        assert response.status_code == 200
        assert pull_time < 0.5  # Under 500ms

if __name__ == "__main__":
    pytest.main([__file__, "-v"])