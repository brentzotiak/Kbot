#!/usr/bin/env python3
"""
KBOT Tier 1 MVP Test Suite
Tests all customer service scenarios for website-only bot
"""

import subprocess
import sys
from typing import List, Tuple

def run_kbot_test(url: str, question: str) -> str:
    """Run KBOT and return the response"""
    try:
        result = subprocess.run([
            sys.executable, "KBOT/kbot_simple.py", url, question
        ], capture_output=True, text=True, timeout=45)  # Increased timeout
        
        # Extract just the response line (starts with 💬)
        lines = result.stdout.split('\n')
        for line in lines:
            if line.startswith('💬'):
                return line[2:].strip()  # Remove emoji and space
        
        return "No response found"
    except subprocess.TimeoutExpired:
        return "TIMEOUT - Request took too long"
    except Exception as e:
        return f"ERROR: {str(e)}"

def test_tier1_scenarios():
    """Test all Tier 1 MVP scenarios"""
    
    print("="*80)
    print("KBOT TIER 1 MVP TEST SUITE")
    print("="*80)
    
    # Test cases: (url, question, expected_keywords)
    test_cases = [
        # Hours Questions
        ("https://www.crossroadsfitness.com/", "What are your hours?", ["monday", "friday", "am", "pm"]),
        ("https://www.crossroadsfitness.com/", "When do you open?", ["monday", "friday", "am", "pm"]),
        ("https://www.crossroadsfitness.com/", "What time do you close?", ["monday", "friday", "am", "pm"]),
        
        # Pricing Questions  
        ("https://www.crossroadsfitness.com/", "How much does membership cost?", ["$", "25", "month"]),
        ("https://www.crossroadsfitness.com/", "What are your prices?", ["$", "25"]),
        ("https://www.crossroadsfitness.com/", "How much is it to join?", ["$", "25"]),
        
        # Location Questions
        ("https://www.crossroadsfitness.com/", "What is your address?", ["2768", "compass", "drive"]),
        ("https://www.crossroadsfitness.com/", "Where are you located?", ["2768", "compass", "drive"]),
        ("https://www.crossroadsfitness.com/", "How do I find you?", ["2768", "compass", "drive"]),
        
        # Contact Questions
        ("https://www.crossroadsfitness.com/", "What is your phone number?", ["970", "242", "8746"]),
        ("https://www.crossroadsfitness.com/", "How can I call you?", ["970", "242", "8746"]),
        ("https://www.crossroadsfitness.com/", "What is your contact info?", ["970", "242", "8746"]),
        
        # Services Questions
        ("https://www.crossroadsfitness.com/", "What classes do you offer?", ["class", "yoga", "fitness"]),
        ("https://www.crossroadsfitness.com/", "Do you have personal training?", ["training", "trainer"]),
        ("https://www.crossroadsfitness.com/", "What amenities do you have?", ["amenities", "facility"]),
        
        # Escalation Triggers
        ("https://www.crossroadsfitness.com/", "I need to speak to a human", ["connect", "team"]),
        ("https://www.crossroadsfitness.com/", "This is ridiculous", ["connect", "team"]),
        ("https://www.crossroadsfitness.com/", "I want to talk to a manager", ["connect", "team"]),
        
        # Information Not Available (should provide contact or generic help)
        ("https://www.crossroadsfitness.com/", "What is your return policy?", ["don't have", "call", "help"]),
        ("https://www.crossroadsfitness.com/", "Do you deliver?", ["don't have", "call", "help"]),
        
        # Different Website Tests
        ("https://www.starbucks.com/", "What are your hours?", ["don't have", "call", "help"]),  # Should provide fallback
        ("https://www.goldsgym.com/", "What do you offer?", ["training", "fitness", "gym", "classes", "amenities"]),
        
        # Planet Fitness Tests
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "What is your address?", ["2401", "north", "ave"]),
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "What is your phone number?", ["970", "628", "1261"]),
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "What are your hours?", ["12:00", "am", "pm"]),
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "How much does membership cost?", ["$", "15", "24.99"]),
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "What memberships do you offer?", ["classic", "black", "card"]),
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "What amenities do you have?", ["hydromassage", "tanning", "massage"]),
        ("https://www.planetfitness.com/gyms/grand-junction-co/", "What equipment do you have?", ["treadmill", "elliptical", "strength"]),
        
        # Zone Fitness Tests - Based on website headers
        ("https://zonefitnessgj.com/", "What is your address?", ["403", "kennedy", "avenue"]),
        ("https://zonefitnessgj.com/", "What is your phone number?", ["970", "985", "8709"]),
        ("https://zonefitnessgj.com/", "Tell me about your company", ["zone", "fitness", "training"]),  # About Us
        ("https://zonefitnessgj.com/", "What health services do you offer?", ["health", "works", "therapy"]),  # What the Health Works
        ("https://zonefitnessgj.com/", "What training services do you provide?", ["training", "personal", "group"]),  # Training Services
        ("https://zonefitnessgj.com/", "Do you offer nutrition coaching?", ["nutrition", "program", "coaching"]),  # Nutrition
        ("https://zonefitnessgj.com/", "Do you have client testimonials?", ["testimonial", "client", "success"]),  # Testimonials
        ("https://zonefitnessgj.com/", "How can I contact you?", ["contact", "970", "kennedy"]),  # Contact
        
        # PCP Medical Tests - Based on website content
        ("https://www.pcpgj.com/", "What is your address?", ["3150", "12th", "street"]),
        ("https://www.pcpgj.com/", "What locations do you have?", ["grand junction", "fruita", "wellington"]),
        ("https://www.pcpgj.com/", "What services do you offer?", ["family", "pediatric", "diagnostics"]),
        ("https://www.pcpgj.com/", "Do you offer physical therapy?", ["physical", "therapy", "specialty"]),
        ("https://www.pcpgj.com/", "What is telehealth?", ["telehealth", "appointment", "care"]),
        ("https://www.pcpgj.com/", "How do I schedule an appointment?", ["scheduling", "appointment", "portal"]),
    ]
    
    passed = 0
    failed = 0
    
    for i, (url, question, expected_keywords) in enumerate(test_cases, 1):
        print(f"\nTest {i:2d}: {question}")
        print(f"URL: {url}")
        
        response = run_kbot_test(url, question)
        print(f"Response: {response}")
        
        # Check if response contains expected keywords
        response_lower = response.lower()
        found_keywords = [kw for kw in expected_keywords if kw.lower() in response_lower]
        
        if len(found_keywords) >= 1:  # At least one keyword should match
            print(f"✅ PASS - Found keywords: {found_keywords}")
            passed += 1
        else:
            print(f"❌ FAIL - Expected keywords: {expected_keywords}")
            print(f"         Found keywords: {found_keywords}")
            failed += 1
        
        print("-" * 60)
    
    # Summary
    print(f"\nTEST SUMMARY:")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"📊 Success Rate: {passed/(passed+failed)*100:.1f}%")
    
    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! Tier 1 MVP is ready for deployment.")
    else:
        print(f"\n⚠️  {failed} tests failed. Review responses above.")
    
    print("="*80)

def test_response_quality():
    """Test response quality according to Customer Service OS"""
    
    print("\n" + "="*80)
    print("RESPONSE QUALITY TESTS (Customer Service OS Compliance)")
    print("="*80)
    
    quality_tests = [
        ("https://www.crossroadsfitness.com/", "What are your hours?", "concise", 50),  # Should be under 50 chars
        ("https://www.crossroadsfitness.com/", "How much is membership?", "lead_with_answer", True),  # Should start with price/answer
        ("https://www.crossroadsfitness.com/", "I need help", "no_corporate_jargon", ["value", "appreciate", "sincerely"]),  # Should avoid these
    ]
    
    for i, (url, question, test_type, criteria) in enumerate(quality_tests, 1):
        print(f"\nQuality Test {i}: {test_type}")
        print(f"Question: {question}")
        
        response = run_kbot_test(url, question)
        print(f"Response: {response}")
        
        if test_type == "concise":
            if len(response) <= criteria:
                print(f"✅ PASS - Response is concise ({len(response)} chars <= {criteria})")
            else:
                print(f"❌ FAIL - Response too long ({len(response)} chars > {criteria})")
        
        elif test_type == "lead_with_answer":
            # Should start with the actual answer, not apologies
            if any(response.lower().startswith(word) for word in ["we're", "$", "you can", "we have"]):
                print("✅ PASS - Leads with answer")
            else:
                print("❌ FAIL - Doesn't lead with answer")
        
        elif test_type == "no_corporate_jargon":
            jargon_found = [word for word in criteria if word.lower() in response.lower()]
            if not jargon_found:
                print("✅ PASS - No corporate jargon")
            else:
                print(f"❌ FAIL - Found jargon: {jargon_found}")
        
        print("-" * 60)

if __name__ == "__main__":
    # Check if JINA_API_KEY is set
    import os
    if not os.getenv("JINA_API_KEY"):
        print("⚠️ ERROR: JINA_API_KEY environment variable not set")
        print("Set your API key: export JINA_API_KEY='your_key_here'")
        sys.exit(1)
    
    test_tier1_scenarios()
    test_response_quality()
