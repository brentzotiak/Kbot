#!/usr/bin/env python3
"""
KBOT Tier 1 - Customer Service OS Implementation
Website-only bot following ARC framework (Action → Corrective → Response)
"""

import os
import requests
import sys
import re
from typing import Optional, List, Dict, Any
from datetime import datetime
from urllib.parse import urljoin

# Load environment variables with fallback
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Fallback: manually load .env file if it exists
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value

# Check for required API keys upfront
JINA_API_KEY = os.getenv("JINA_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Don't exit if running as import - just warn
if not JINA_API_KEY and __name__ == "__main__":
    print("⚠️ ERROR: JINA_API_KEY environment variable not set")
    print("Set your Jina API key: export JINA_API_KEY='your_key_here'")
    sys.exit(1)

if not OPENROUTER_API_KEY and __name__ == "__main__":
    print("⚠️ WARNING: OPENROUTER_API_KEY not set - AI fallback disabled")

DEBUG_MODE = os.getenv("KBOT_DEBUG", "").lower() in ["true", "1", "yes"]

def debug_print(message: str):
    """Print debug information if debug mode is enabled"""
    if DEBUG_MODE:
        print(f"🐛 DEBUG: {message}")

def extract_internal_links(content: str, base_url: str, question: str) -> List[str]:
    """Extract internal links from website content based on question context"""
    links = []
    question_lower = question.lower()
    
    # Determine what type of information we're looking for
    info_patterns = {
        'contact': ['contact', 'location', 'about', 'find-us', 'reach-us', 'get-in-touch', 'store-locator', 'directions', 'visit', 'address', 'phone'],
        'membership': ['membership', 'join', 'member', 'benefits', 'my-agd', 'access'],
        'education': ['education', 'courses', 'learning', 'training', 'ce', 'events', 'classes'],
        'services': ['services', 'practice', 'tools', 'resources', 'advocacy'],
        'about': ['about', 'why', 'mission', 'vision', 'organization']
    }
    
    # Determine question category
    relevant_patterns = []
    if any(word in question_lower for word in ['contact', 'phone', 'address', 'location', 'where', 'reach']):
        relevant_patterns.extend(info_patterns['contact'])
    if any(word in question_lower for word in ['join', 'member', 'benefit', 'why']):
        relevant_patterns.extend(info_patterns['membership'])
        relevant_patterns.extend(info_patterns['about'])
    if any(word in question_lower for word in ['class', 'course', 'education', 'event', 'training', 'ce']):
        relevant_patterns.extend(info_patterns['education'])
    if any(word in question_lower for word in ['service', 'offer', 'do', 'practice', 'tool']):
        relevant_patterns.extend(info_patterns['services'])
    
    # If no specific category, use all patterns
    if not relevant_patterns:
        for pattern_list in info_patterns.values():
            relevant_patterns.extend(pattern_list)
    
    lines = content.split('\n')
    for line in lines:
        # Look for links in markdown format [text](link)
        if '[' in line and '](' in line and ')' in line:
            # Extract links that might contain relevant info
            for pattern in relevant_patterns:
                if pattern.lower() in line.lower():
                    # Extract the URL from [text](url) format
                    start = line.find('](') + 2
                    end = line.find(')', start)
                    if start > 1 and end > start:
                        link = line[start:end].strip()
                        if not link:
                            continue
                        # Root-relative links (/membership) resolve against the
                        # site origin. Path-relative links resolve against the page.
                        # Concatenating onto the full page URL sends both to the wrong path.
                        full_url = urljoin(base_url, link)

                        if full_url not in links and not any(skip in full_url for skip in ['#', 'javascript:', 'mailto:']):
                            links.append(full_url)
                            debug_print(f"Found relevant link: {full_url}")
    
    # Add specific pages based on website and question type
    if 'crossroadsfitness.com' in base_url.lower():
        contact_url = urljoin(base_url, '/contact-crossroads')
        if contact_url not in links:
            links.insert(0, contact_url)
            debug_print(f"Added specific contact page: {contact_url}")
    
    elif 'agd.org' in base_url.lower():
        # Add key AGD pages based on question type
        agd_pages = []
        if any(word in question_lower for word in ['join', 'member', 'benefit', 'why']):
            agd_pages.extend(['/membership', '/my-agd/benefits/member-benefits'])
        if any(word in question_lower for word in ['class', 'course', 'education', 'event', 'ce']):
            agd_pages.extend(['/my-agd/benefits/continuing-education', '/my-agd/benefits/continuing-education/agd-events-listing'])
        if any(word in question_lower for word in ['service', 'practice', 'tool']):
            agd_pages.extend(['/practice/tools/practice-resources'])
        if any(word in question_lower for word in ['about', 'organization']):
            agd_pages.extend(['/about-agd'])
        
        for page in agd_pages:
            full_url = urljoin(base_url, page)
            if full_url not in links:
                links.append(full_url)
                debug_print(f"Added AGD page: {full_url}")
    
    elif 'zonefitnessgj.com' in base_url.lower():
        # Add key Zone Fitness pages based on question type
        zone_pages = []
        if any(word in question_lower for word in ['contact', 'phone', 'address', 'location']):
            zone_pages.append('/contact/')
        if any(word in question_lower for word in ['service', 'training', 'offer', 'do']):
            zone_pages.extend(['/services/', '/what-the-health/'])
        if any(word in question_lower for word in ['about', 'who', 'owner']):
            zone_pages.extend(['/about-us/', '/trainers/'])
        if any(word in question_lower for word in ['nutrition', 'health', 'program']):
            zone_pages.append('/nutritional-programscoaching/')
        
        for page in zone_pages:
            full_url = urljoin(base_url, page)
            if full_url not in links:
                links.append(full_url)
                debug_print(f"Added Zone Fitness page: {full_url}")
    
    elif 'pcpgj.com' in base_url.lower():
        # Add key PCP pages based on question type
        pcp_pages = []
        if any(word in question_lower for word in ['contact', 'phone', 'address', 'location']):
            pcp_pages.append('/about/')
        if any(word in question_lower for word in ['service', 'offer', 'do', 'care', 'medical']):
            pcp_pages.extend(['/about/', '/family-physicians-of-western-colorado/', '/western-colorado-pediatrics/'])
        if any(word in question_lower for word in ['about', 'who', 'history']):
            pcp_pages.append('/about/')
        if any(word in question_lower for word in ['therapy', 'physical', 'nutrition']):
            pcp_pages.extend(['/physical-therapy-specialty-center/', '/nutrition-therapy-wellness/'])
        
        for page in pcp_pages:
            full_url = urljoin(base_url, page)
            if full_url not in links:
                links.append(full_url)
                debug_print(f"Added PCP page: {full_url}")
    
    return links[:4]  # Increase to 4 pages for better coverage

def scrape_website(url: str, question: str = "") -> str:
    """Scrape website content using Jina AI - ANCHOR #1: Check data first"""
    try:
        # First scrape the main page
        jina_url = f"https://r.jina.ai/{url}"
        headers = {"Authorization": f"Bearer {JINA_API_KEY}"}
        debug_print(f"Scraping main page: {jina_url}")
        
        response = requests.get(jina_url, headers=headers, timeout=30)
        
        if response.status_code != 200:
            return f"ERROR: HTTP {response.status_code}"
        
        main_content = response.text
        debug_print(f"Scraped main page: {len(main_content)} characters")
        
        # Extract potential relevant pages based on question
        internal_links = extract_internal_links(main_content, url, question)
        
        # Scrape additional pages for more complete information
        additional_content = ""
        for i, link in enumerate(internal_links):
            try:
                debug_print(f"Scraping additional page {i+1}/{len(internal_links)}: {link}")
                additional_jina_url = f"https://r.jina.ai/{link}"
                additional_response = requests.get(additional_jina_url, headers=headers, timeout=15)
                
                if additional_response.status_code == 200:
                    page_content = additional_response.text
                    # Only add if we got substantial content (not just titles/headers)
                    if len(page_content.strip()) > 200:
                        additional_content += f"\n\n--- Page {i+1}: {link} ---\n"
                        additional_content += page_content
                        debug_print(f"Scraped additional page: {len(page_content)} characters")
                    else:
                        debug_print(f"Skipped page with minimal content: {len(page_content)} characters")
                else:
                    debug_print(f"Failed to scrape {link}: HTTP {additional_response.status_code}")
            except Exception as e:
                debug_print(f"Error scraping {link}: {str(e)}")
                continue
        
        # Combine all content
        combined_content = main_content + additional_content
        debug_print(f"Total combined content: {len(combined_content)} characters")
        
        return combined_content
        
    except Exception as e:
        return f"ERROR: {str(e)}"

def detect_escalation_triggers(question: str) -> bool:
    """Detect if customer needs human escalation"""
    escalation_phrases = [
        "speak to a human", "talk to a person", "human agent", "real person",
        "manager", "supervisor", "this is ridiculous", "fed up", "cancel everything",
        "lawyer", "legal action", "sue", "complaint", "better business bureau"
    ]
    
    question_lower = question.lower()
    return any(phrase in question_lower for phrase in escalation_phrases)

def find_hours_info(content: str) -> Optional[str]:
    """Find hours/schedule information - ANCHOR #4: Verify with real data"""
    lines = content.split('\n')
    best_matches = []
    
    for line in lines:
        line_lower = line.lower().strip()
        clean = line.strip()
        
        # Skip navigation, links, or very short lines
        if len(clean) < 8 or '[' in clean or 'http' in clean or clean.startswith('#'):
            continue
            
        # Look for specific hour patterns
        # Pattern 1: Day followed by time (Monday: 7:00 AM-5:00 PM)
        if re.search(r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday):\s*\d+:\d+', line_lower):
            best_matches.append((3, clean))
            debug_print(f"Hours match (day:time): {clean}")
            continue
            
        # Pattern 2: Hours of Operation section
        if 'hours of operation' in line_lower and len(clean) > 15:
            best_matches.append((2, clean))
            debug_print(f"Hours match (operation): {clean}")
            continue
            
        # Pattern 3: Time ranges with AM/PM
        if re.search(r'\d+:\d+\s*(am|pm)[-–]\d+:\d+\s*(am|pm)', line_lower):
            best_matches.append((3, clean))
            debug_print(f"Hours match (time range): {clean}")
            continue
            
        # Pattern 4: Day names with times
        if any(day in line_lower for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']) and any(time in line_lower for time in ['am', 'pm', ':']):
            if len(clean) > 10 and len(clean) < 100:
                best_matches.append((2, clean))
                debug_print(f"Hours match (day+time): {clean}")
                continue
    
    # Return highest scoring match
    if best_matches:
        best_matches.sort(key=lambda x: x[0], reverse=True)
        return best_matches[0][1]
    
    return None

def find_pricing_info(content: str, question: str) -> Optional[str]:
    """Find pricing/cost information"""
    price_patterns = ['$', 'price', 'cost', 'fee', 'membership', 'rate', 'pricing', 'dues', 'charge', 'join']
    lines = content.split('\n')
    matches = []
    
    # Extract specific service/product from question
    question_lower = question.lower()
    service_keywords = []
    if 'membership' in question_lower:
        service_keywords.extend(['membership', 'member', 'join'])
    if 'class' in question_lower:
        service_keywords.append('class')
    if 'training' in question_lower:
        service_keywords.append('training')
    
    for line in lines:
        line_lower = line.lower().strip()
        clean = line.strip()
        
        if len(clean) < 10 or '[' in clean or 'http' in clean or clean.startswith('#'):
            continue
            
        # Look for price information - be more flexible
        if any(pattern in line_lower for pattern in price_patterns):
            # Prioritize lines with actual dollar amounts
            has_dollar = '$' in line
            has_number = re.search(r'\d+', line)
            has_service = any(keyword in line_lower for keyword in service_keywords) if service_keywords else True
            
            if has_dollar and has_number:
                matches.append(clean)
                debug_print(f"Pricing match: {clean}")
            elif has_number and any(word in line_lower for word in ['month', 'year', 'day', 'week', 'join', 'membership']):
                if has_service:
                    matches.append(clean)
                    debug_print(f"Pricing match: {clean}")
    
    return matches[0] if matches else None

def find_location_info(content: str) -> Optional[str]:
    """Find address/location information"""
    lines = content.split('\n')
    matches = []
    
    for line in lines:
        line_lower = line.lower().strip()
        clean = line.strip()
        
        if len(clean) < 8 or 'http' in clean or clean.startswith('#'):
            continue
            
        # Look for specific address patterns
        # Pattern 1: Street addresses with numbers (more flexible)
        if re.search(r'\d+.*(?:walnut|compass|drive|street|st|avenue|ave|road|rd|5th|huguenot|north|kennedy|12th|wellington|kokopelli|blvd)', line_lower):
            # Skip lines that are clearly not addresses (like questions)
            if not any(skip in line_lower for skip in ['can you', 'agree to', 'commit', '?', 'question']):
                matches.append(clean)
                debug_print(f"Location match (street): {clean}")
        # Pattern 2: City, State patterns
        elif re.search(r'(?:grand junction|midlothian),?\s*(?:co|va)\s*\d{5}?', line_lower):
            matches.append(clean)
            debug_print(f"Location match (city): {clean}")
        # Pattern 3: Location headers
        elif any(word in line_lower for word in ['north location', 'downtown location']) and 'location' in line_lower:
            matches.append(clean)
            debug_print(f"Location match (header): {clean}")
        # Pattern 4: Lines with specific address numbers and street names
        elif any(num in line for num in ['2768', '132', '1529', '2401', '403', '3150', '1120', '455', '456']) and any(word in line_lower for word in ['compass', 'drive', 'walnut', 'ave', 'huguenot', 'road', 'north', 'kennedy', '12th', 'wellington', 'kokopelli']):
            # Make sure it's actually an address line, not just mentioning the number
            if any(addr_word in line_lower for addr_word in ['located', 'address', 'avenue', 'drive', 'street', 'unit']) and not any(skip in line_lower for skip in ['can you', 'agree to', 'commit', '?']):
                # Extract just the address part if it's in a long paragraph
                if len(clean) > 100:
                    # Look for the address pattern within the paragraph
                    address_match = re.search(r'\d+\s+[A-Za-z\s]+(?:Avenue|Ave|Drive|Dr|Street|St|Road|Rd)\s+(?:Unit\s+#?\d+\s+)?[A-Za-z\s]+,?\s*(?:CO|VA)\s*\d{5}?', line)
                    if address_match:
                        matches.append(address_match.group().strip())
                        debug_print(f"Location match (extracted address): {address_match.group().strip()}")
                    else:
                        matches.append(clean)
                        debug_print(f"Location match (address number): {clean}")
                else:
                    matches.append(clean)
                    debug_print(f"Location match (address number): {clean}")
        # Pattern 5: Lines that look like full addresses
        elif re.search(r'\d+\s+\w+\s+(?:ave|avenue|st|street|rd|road|dr|drive)', line_lower):
            matches.append(clean)
            debug_print(f"Location match (full address): {clean}")
    
    return matches[0] if matches else None

def find_contact_info(content: str) -> Optional[str]:
    """Find phone/contact information"""
    lines = content.split('\n')
    phone_matches = []
    
    for line in lines:
        line_lower = line.lower().strip()
        clean = line.strip()
        
        if len(clean) < 8 or clean.startswith('#'):
            continue
            
        # Skip lines with image markup or complex formatting
        if any(skip in clean for skip in ['![', '](', 'Image', 'icon', 'svg']):
            # But still extract phone numbers from them
            phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', line)
            if phone_match:
                # Extract just the phone number, not the whole line
                phone_matches.append(phone_match.group())
                debug_print(f"Contact match (extracted phone): {phone_match.group()}")
            continue
            
        # Look for phone number patterns - be very aggressive
        # Pattern 1: Standard phone formats including (970) 305-8727
        phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', line)
        if phone_match:
            # If the line is very long (paragraph), extract just the phone number
            if len(clean) > 100:
                phone_matches.append(phone_match.group())
                debug_print(f"Contact match (extracted from long line): {phone_match.group()}")
            else:
                phone_matches.append(clean)
                debug_print(f"Contact match (phone): {clean}")
            continue
            
        # Pattern 2: Lines with area codes followed by numbers
        if re.search(r'(?:970|804)[-.\s\)]?\d{3}[-.\s]?\d{4}', line):
            phone_matches.append(clean)
            debug_print(f"Contact match (area code): {clean}")
            continue
            
        # Pattern 3: Lines that contain area codes and sufficient digits
        if any(code in line for code in ['970', '804']):
            digit_count = sum(1 for char in line if char.isdigit())
            if digit_count >= 10:  # Enough digits for a full phone number
                # Extract just the phone number if it's in a long paragraph
                phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', line)
                if phone_match and len(clean) > 100:
                    phone_matches.append(phone_match.group())
                    debug_print(f"Contact match (extracted phone from paragraph): {phone_match.group()}")
                else:
                    phone_matches.append(clean)
                    debug_print(f"Contact match (area code+digits): {clean}")
                continue
        
        # Pattern 4: Lines with location labels followed by phone numbers
        if re.search(r'(?:north|downtown|call|phone):\s*\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', line_lower):
            phone_matches.append(clean)
            debug_print(f"Contact match (location+phone): {clean}")
            continue
            
        # Pattern 5: Bold phone numbers like **804-430-3010**
        if re.search(r'\*\*\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\*\*', line):
            phone_matches.append(clean)
            debug_print(f"Contact match (bold phone): {clean}")
            continue
            
        # Pattern 6: Lines containing specific numbers we know exist
        if any(num in line for num in ['970-242-8746', '970-241-7800', '970-305-8727', '804-430-3010', '970-628-1261', '970-985-8709', '985-8709']):
            # Extract just the phone number if it's in a long paragraph
            phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', line)
            if phone_match and len(clean) > 100:
                phone_matches.append(phone_match.group())
                debug_print(f"Contact match (extracted known number): {phone_match.group()}")
            else:
                phone_matches.append(clean)
                debug_print(f"Contact match (known number): {clean}")
    
    return phone_matches[0] if phone_matches else None

def find_services_info(content: str, question: str) -> Optional[str]:
    """Find services/amenities information"""
    question_lower = question.lower()
    
    # Extract service terms from question
    service_terms = []
    if any(word in question_lower for word in ['class', 'classes']):
        service_terms.extend(['class', 'classes', 'fitness', 'yoga', 'pilates', 'zumba', 'spin', 'course', 'workshop', 'education', 'learning'])
    if any(word in question_lower for word in ['service', 'services', 'offer']):
        service_terms.extend(['service', 'services', 'offer', 'available', 'provide', 'benefits', 'membership'])
    if any(word in question_lower for word in ['amenities', 'amenity', 'facilities']):
        service_terms.extend(['amenities', 'amenity', 'facility', 'facilities', 'equipment'])
    if 'training' in question_lower:
        service_terms.extend(['training', 'trainer', 'personal'])
    if 'pool' in question_lower or 'swim' in question_lower:
        service_terms.extend(['pool', 'swim', 'water', 'aqua'])
    if any(word in question_lower for word in ['join', 'member', 'benefit']):
        service_terms.extend(['member', 'membership', 'benefits', 'join', 'exclusive', 'education', 'networking'])
    if any(word in question_lower for word in ['event', 'register', 'registration']):
        service_terms.extend(['event', 'register', 'registration', 'workshop', 'symposium', 'conference'])
    
    if not service_terms:
        return None
    
    lines = content.split('\n')
    matches = []
    
    for line in lines:
        line_lower = line.lower().strip()
        clean = line.strip()
        
        if len(clean) < 15 or '[' in clean or 'http' in clean or clean.startswith('#'):
            continue
            
        if any(term in line_lower for term in service_terms):
            # Prioritize longer, more descriptive lines
            if len(clean) > 50:
                matches.append(clean)
                debug_print(f"Services match: {clean}")
    
    return matches[0] if matches else None

def find_answer(question: str, content: str) -> Optional[str]:
    """ANCHOR #7: Resolve fast - get complete answer in one response"""
    if content.startswith("ERROR"):
        return None
    
    question_lower = question.lower()
    debug_print(f"Analyzing question: {question}")
    
    # Check escalation triggers first
    if detect_escalation_triggers(question):
        return "ESCALATE_HUMAN"
    
    # Try different information types in order of specificity
    if any(word in question_lower for word in ['hour', 'open', 'close', 'schedule', 'time']):
        result = find_hours_info(content)
        if result:
            return f"HOURS:{result}"
    
    if any(word in question_lower for word in ['price', 'cost', '$', 'fee', 'membership', 'dues', 'much']):
        result = find_pricing_info(content, question)
        if result:
            return f"PRICE:{result}"
    
    if any(word in question_lower for word in ['address', 'location', 'where', 'directions', 'find']):
        result = find_location_info(content)
        if result:
            return f"LOCATION:{result}"
    
    if any(word in question_lower for word in ['phone', 'call', 'contact', 'number', 'reach']):
        result = find_contact_info(content)
        if result:
            return f"CONTACT:{result}"
    
    if any(word in question_lower for word in ['service', 'class', 'amenities', 'offer', 'do', 'have', 'training', 'pool', 'join', 'member', 'benefit', 'why', 'event', 'register']):
        result = find_services_info(content, question)
        if result:
            return f"SERVICES:{result}"
    
    debug_print("No matches found for any question type")
    return None

def format_response(answer_type: str, answer_data: str, question: str) -> str:
    """ANCHOR #2: Be concise - lead with solution, 2-3 sentences max - WITH PERSONALITY!"""
    
    if answer_type == "ESCALATE_HUMAN":
        return "I'll connect you with our team right away! 🌟"
    
    elif answer_type == "HOURS":
        # Clean up hours response
        clean_hours = answer_data.strip()
        # Remove markdown formatting and extra characters
        clean_hours = re.sub(r'\*+\s*', '', clean_hours)  # Remove asterisks
        clean_hours = re.sub(r'^\s*-\s*', '', clean_hours)  # Remove leading dashes
        return f"We're open {clean_hours}! 💪"
    
    elif answer_type == "PRICE":
        # Clean up pricing response to lead with answer
        if '$' in answer_data:
            # Clean up incomplete sentences
            clean_price = answer_data.strip()
            if clean_price.endswith(' and'):
                clean_price = clean_price[:-4]  # Remove trailing " and"
            if not clean_price.endswith('.'):
                clean_price += '.'
            return f"{clean_price} 🎯"
        else:
            return f"{answer_data}. 💫"
    
    elif answer_type == "LOCATION":
        # Clean up location response - extract just the address if it's in a paragraph
        clean_location = answer_data.strip()
        
        # If it's a long paragraph, extract just the address
        if len(clean_location) > 100:
            # Look for address pattern within the text
            address_match = re.search(r'\d+\s+[A-Za-z\s]+(?:Avenue|Ave|Drive|Dr|Street|St|Road|Rd)\s+(?:Unit\s+#?\d+\s+)?[A-Za-z\s]+,?\s*(?:CO|VA)\s*\d{5}?', clean_location)
            if address_match:
                clean_location = address_match.group().strip()
        
        if clean_location.startswith('Title:'):
            # Extract just the address part
            parts = clean_location.split('|')
            if len(parts) > 1:
                clean_location = parts[-1].strip()
            else:
                clean_location = clean_location.replace('Title:', '').strip()
        
        return f"We're at {clean_location}! 🏠"
    
    elif answer_type == "CONTACT":
        # Clean up contact response - extract just phone number if it's messy
        clean_contact = answer_data.strip()
        # If it contains image markup or complex formatting, extract just the phone number
        phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', clean_contact)
        if phone_match and any(skip in clean_contact for skip in ['![', '](', 'Image', 'icon']):
            clean_contact = phone_match.group()
        return f"Call us at {clean_contact}! 📞"
    
    elif answer_type == "SERVICES":
        # Truncate very long service descriptions
        clean_services = answer_data.strip()
        if len(clean_services) > 150:
            # Find first sentence or reasonable break point
            sentences = clean_services.split('. ')
            if len(sentences) > 1:
                clean_services = sentences[0] + '.'
        return f"{clean_services} 🌟"
    
    else:
        return answer_data

def get_fallback_message(question: str, content: str) -> str:
    """ANCHOR #3: Empathy once, then provide real contact info when possible - WITH PERSONALITY!"""
    
    # Try to find any contact info from the website to provide
    contact_info = find_contact_info(content)
    
    # Clean up contact info if it's messy
    if contact_info:
        phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', contact_info)
        if phone_match and len(contact_info) > 50:
            contact_info = phone_match.group()
    
    # Build fallback message with real contact info if available
    if contact_info:
        return f"I don't have that info, but call {contact_info} - they'll help! 💝"
    else:
        # No contact info found - generic fallback
        return "I don't have that info. Please contact them directly! 🌟"

def call_openrouter_ai(question: str, content: str) -> Optional[str]:
    """Call OpenRouter API for AI-powered responses when pattern matching fails"""
    if not OPENROUTER_API_KEY:
        return None
    
    try:
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Truncate content to avoid token limits
        truncated_content = content[:4000] if len(content) > 4000 else content
        
        prompt = f"""You are a helpful customer service assistant. Based on the website content below, answer the customer's question concisely and enthusiastically.

Website Content:
{truncated_content}

Customer Question: {question}

Instructions:
- Be concise (2-3 sentences max)
- Lead with the answer
- Use enthusiastic tone with emojis
- If you can't find the answer in the content, say "I don't have that info, but call [phone if available] - they'll help! 💝"
- Don't make up information not in the content

Answer:"""

        data = {
            "model": "anthropic/claude-3-5-sonnet-20241022",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 200,
            "temperature": 0.3
        }
        
        debug_print("Calling OpenRouter AI for fallback response")
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result['choices'][0]['message']['content'].strip()
            debug_print(f"OpenRouter AI response: {ai_response}")
            return ai_response
        else:
            debug_print(f"OpenRouter API error: {response.status_code}")
            return None
            
    except Exception as e:
        debug_print(f"OpenRouter API call failed: {str(e)}")
        return None

def answer_question(website_url: str, question: str) -> str:
    """Main function - ANCHOR #1: Check data first, ANCHOR #7: Resolve fast"""
    
    # ANCHOR #1: Get data first
    debug_print(f"Scraping website: {website_url}")
    content = scrape_website(website_url, question)
    
    if content.startswith("ERROR"):
        return f"I can't access the website right now. Please try again later or contact them directly."
    
    # ANCHOR #4: Verify with real data
    debug_print(f"Searching for: {question}")
    raw_answer = find_answer(question, content)
    
    if raw_answer:
        if raw_answer == "ESCALATE_HUMAN":
            return "I'll connect you with our team right away. One moment please."
        
        # Parse answer type and data
        if ':' in raw_answer:
            answer_type, answer_data = raw_answer.split(':', 1)
            return format_response(answer_type, answer_data, question)
        else:
            return raw_answer
    else:
        # Try AI fallback before escalating
        ai_response = call_openrouter_ai(question, content)
        if ai_response:
            return ai_response
        
        # ANCHOR #5: Escalate intelligently - Tier 1 only has website content
        return get_fallback_message(question, content)

def show_usage():
    """Show usage information"""
    print("\n" + "="*60)
    print("KBOT Tier 1 - Customer Service Bot")
    print("="*60)
    print("TIER 1 CAPABILITIES:")
    print("✓ Answer questions from website content")
    print("✓ Hours, prices, services, contact info")
    print("✓ Concise responses (2-3 sentences max)")
    print("✓ Escalate when info not available")
    print("\nTIER 1 LIMITATIONS:")
    print("✗ No order tracking (not in Tier 1)")
    print("✗ No refund processing (not in Tier 1)")
    print("✗ No customer accounts (not in Tier 1)")
    print("\nUSAGE:")
    print('python3 kbot_simple.py "https://example.com" "What are your hours?"')
    print("\nENVIRONMENT:")
    print("JINA_API_KEY - Required: Your Jina AI API key")
    print("KBOT_DEBUG   - Optional: Set to 'true' for debug output")
    print("="*60 + "\n")

def main():
    """Main entry point"""
    if len(sys.argv) < 3:
        show_usage()
        sys.exit(1)
    
    url = sys.argv[1]
    question = ' '.join(sys.argv[2:])
    
    # Customer Service OS Response
    print("\n" + "="*60)
    print("🤖 KBOT Tier 1 Customer Service")
    print("="*60)
    
    result = answer_question(url, question)
    print(f"💬 {result}")
    
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
