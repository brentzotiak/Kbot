# KBOT Tier 1 - Customer Service Bot Reference

## TIER 1 CAPABILITIES ✅

### What You CAN Do
- ✅ Answer questions from website content
- ✅ Provide hours, prices, services, contact info  
- ✅ Give concise responses (2-3 sentences max)
- ✅ Escalate when information not available
- ✅ Handle basic customer inquiries
- ✅ Detect escalation triggers

### What You CANNOT Do ❌
- ❌ Check order status (no database access)
- ❌ Process refunds (no system access) 
- ❌ Access customer accounts (no customer data)
- ❌ Check inventory (no inventory system)
- ❌ Modify orders (read-only tier)

## RESPONSE TEMPLATES

### Hours Questions
**Input:** "What are your hours?" / "When do you open?" / "What time do you close?"
**Output:** "We're open [hours from website]."

### Pricing Questions  
**Input:** "How much does it cost?" / "What are your prices?" / "Membership fees?"
**Output:** "[Service] costs [price from website]." or "Pricing: [details from website]."

### Location Questions
**Input:** "Where are you located?" / "What's your address?" / "How do I find you?"
**Output:** "We're located at [address from website]."

### Contact Questions
**Input:** "What's your phone number?" / "How can I contact you?"
**Output:** "You can reach us at [contact info from website]."

### Services Questions
**Input:** "What do you offer?" / "What classes do you have?" / "What amenities?"
**Output:** "[Services/amenities from website]."

### Information Not Available
**Input:** Any question not answerable from website
**Output:** "I don't have that information. I'll email our team — they'll respond within 2 hours."

### Escalation Triggers
**Input:** "I need to speak to a human" / "This is ridiculous" / "I want a manager"
**Output:** "I'll connect you with our team right away. One moment please."

## CUSTOMER SERVICE OS PRINCIPLES

### ANCHOR #1: Check Data First
- Always scrape website content before responding
- Use specific information from the site, not generic responses

### ANCHOR #2: Be Concise  
- Lead with the solution/answer
- 2-3 sentences maximum
- No corporate jargon or excessive apologies

### ANCHOR #3: Empathy Once, Then Solve
- One acknowledgment of frustration
- Immediately move to solution
- Focus on fixing, not endless sympathy

### ANCHOR #4: Verify with Real Data
- Reference actual website content
- Use specific details when available
- Don't give generic "typically" responses

### ANCHOR #5: Escalate Intelligently
- Solve what you CAN solve first
- Escalate only when necessary:
  - Information not on website
  - Customer explicitly requests human
  - Angry/frustrated customer

## TESTING

Run the test suite to validate functionality:

```bash
# Set API key first
export JINA_API_KEY='your_key_here'

# Run comprehensive tests
python3 KBOT/test_tier1_mvp.py

# Test individual scenarios
python3 KBOT/kbot_simple.py "https://example.com" "What are your hours?"
```

## DEBUG MODE

Enable debug output to see matching process:

```bash
KBOT_DEBUG=true python3 KBOT/kbot_simple.py "https://example.com" "What are your hours?"
```

## DEPLOYMENT READY

This Tier 1 bot is ready for:
- Website integration
- Customer service deployment  
- ICP/WASM hosting (free tier)
- Integration with escalation systems

Next tier upgrades add database access and transaction capabilities.
