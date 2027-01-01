"""
KBOT API Module - Flask integration for Tier 1 Customer Service Bot
"""

import os
import sys
import json
from typing import Dict, Any, Optional

# Add the KBOT directory to the path so we can import kbot_simple
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from kbot_simple import answer_question
    DEBUG_MODE = True  # Default to debug mode for API
    
    # Define debug_print locally since it might not be exported
    def debug_print(message: str):
        if DEBUG_MODE:
            print(f"🐛 DEBUG: {message}")
            
except ImportError as e:
    print(f"Error importing KBOT functions: {e}")
    
    # Fallback functions if import fails
    def answer_question(website_url: str, question: str) -> str:
        return "KBOT service temporarily unavailable. Please contact support."
    
    def debug_print(message: str):
        pass
    
    DEBUG_MODE = False

def process_kbot_request(website_url: str, question: str) -> Dict[str, Any]:
    """
    Process a KBOT request and return structured response
    
    Args:
        website_url: The website URL to scrape for information
        question: The customer's question
        
    Returns:
        Dict with response, status, and metadata
    """
    
    try:
        # Validate inputs
        if not website_url or not question:
            return {
                "success": False,
                "response": "Please provide both a website URL and a question.",
                "error": "Missing required parameters",
                "escalate": False
            }
        
        # Check for required API keys
        if not os.getenv("JINA_API_KEY"):
            return {
                "success": False,
                "response": "KBOT service configuration error. Please contact support.",
                "error": "JINA_API_KEY not configured",
                "escalate": True
            }
        
        # OpenRouter is optional for AI fallback
        if not os.getenv("OPENROUTER_API_KEY"):
            debug_print("OpenRouter API key not configured - AI fallback disabled")
        
        # Process the question using KBOT
        debug_print(f"Processing KBOT request: {website_url} | {question}")
        response = answer_question(website_url, question)
        
        # Determine if this should escalate to human
        escalate_triggers = [
            "I'll connect you with our team",
            "connect you with our team right away",
            "One moment please"
        ]
        
        should_escalate = any(trigger in response for trigger in escalate_triggers)
        
        return {
            "success": True,
            "response": response,
            "website_url": website_url,
            "question": question,
            "escalate": should_escalate,
            "tier": "1"
        }
        
    except Exception as e:
        debug_print(f"Error processing KBOT request: {str(e)}")
        return {
            "success": False,
            "response": "I'm having trouble right now. Please contact support directly.",
            "error": str(e),
            "escalate": True
        }

def validate_website_url(url: str) -> bool:
    """Validate that the website URL is properly formatted"""
    if not url:
        return False
    
    # Basic URL validation
    if not (url.startswith('http://') or url.startswith('https://')):
        return False
    
    # Check for common malicious patterns
    malicious_patterns = ['javascript:', 'data:', 'file:', 'ftp:']
    if any(pattern in url.lower() for pattern in malicious_patterns):
        return False
    
    return True

def get_kbot_status() -> Dict[str, Any]:
    """Get KBOT service status and configuration"""
    
    jina_configured = bool(os.getenv("JINA_API_KEY"))
    openrouter_configured = bool(os.getenv("OPENROUTER_API_KEY"))
    debug_enabled = os.getenv("KBOT_DEBUG", "").lower() in ["true", "1", "yes"]
    
    capabilities = [
        "Website content analysis",
        "Hours and pricing extraction", 
        "Contact information lookup",
        "Service descriptions",
        "Escalation handling"
    ]
    
    if openrouter_configured:
        capabilities.append("AI-powered fallback responses")
    
    return {
        "service": "KBOT Tier 1 Customer Service Bot",
        "status": "online" if jina_configured else "configuration_error",
        "tier": 1,
        "capabilities": capabilities,
        "limitations": [
            "No order tracking",
            "No refund processing", 
            "No customer accounts",
            "Website content only"
        ],
        "jina_api_configured": jina_configured,
        "openrouter_api_configured": openrouter_configured,
        "debug_mode": debug_enabled
    }
