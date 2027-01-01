# KBOT TIER 1 MVP - COMPLETE BUILD GUIDE

**Status:** Ready to Build  
**Timeline:** 2-3 Weeks  
**Target Launch:** Week 3-4  
**Pricing:** $19/month per business  
**Profitability:** 99.5% margin

---

## TABLE OF CONTENTS

1. [Product Overview](#product-overview)
2. [Architecture](#architecture)
3. [Complete Feature List](#complete-feature-list)
4. [Technical Stack](#technical-stack)
5. [Files Needed](#files-needed)
6. [Build Timeline](#build-timeline)
7. [Message Flows](#message-flows)
8. [Cost Breakdown](#cost-breakdown)
9. [Deployment Checklist](#deployment-checklist)

---

## PRODUCT OVERVIEW

### What It Does

KBOT is an AI customer service bot that:
- Auto-learns from business websites
- Answers customer questions 24/7
- Escalates complex questions to humans via email
- Embeds as a chat widget on any website
- Costs $19/month per business

### What It Doesn't Do (Yet)

- ❌ Database queries (Tier 2)
- ❌ Zendesk integration (Tier 2)
- ❌ Document uploads (Tier 2)
- ❌ Team access (Tier 2)
- ❌ Refund processing (Tier 3)

### Target Market

Small businesses with FAQ-heavy customer support:
- Gyms, restaurants, salons
- Plumbers, electricians, home services
- Real estate agents
- IT consultants
- E-commerce stores
- Literally ANY service business

**Ideal:** 10-100 customer inquiries/day, tired of answering same questions manually

---

## ARCHITECTURE

### System Overview

```
FRONTEND (React/Vercel)
    ↓ HTTP REST API
BACKEND (Flask/DigitalOcean)
    ↓ Candid calls
WIDGET CANISTER (ICP/WASM)
    ↓
KIP-KBOT CANISTER (ICP/WASM - 17 modules)
    ↓
External Services:
    - Anthropic Haiku (fallback AI)
    - Jina AI (website scraping)
    - Email service (escalations)
```

### Infrastructure

| Component | Service | Cost | Purpose |
|-----------|---------|------|---------|
| Frontend | Vercel | FREE | React dashboard, signup |
| Backend | DigitalOcean | $24/month | Auth, database, orchestration |
| Database | PostgreSQL | Included | Lightweight auth + Principal mapping |
| Blockchain | ICP | ~$5/month | Canister hosting, data storage |
| Domain | Any | ~$1/month | kbot.zotiak.ai |
| **Total** | | **~$30/month** | Break-even at 2 customers |

---

## COMPLETE FEATURE LIST

### 1. Auto-Website Learning (The Magic)
- Business enters website URL on signup
- KBOT scrapes entire website (sitemap + crawl)
- Extracts text from every page
- Builds searchable content index
- Updates automatically (weekly re-scrape)

**What It Learns:**
- Business hours & locations
- Services & products
- Pricing information
- Policies (refund, cancellation, privacy)
- Team bios
- Contact information
- FAQ sections
- Any public info on website

**Customer Benefit:** "Zero training required. It already knows your business."

### 2. Smart Question Answering (The Core)
Handles 3 intelligence levels:

**Level 1 (80%):** Direct content match
- Question: "What are your hours?"
- Answer: Found "Hours: Mon-Fri 9-6" on website
- Cost: FREE
- Time: ~100ms

**Level 2 (10%):** Cached response
- Same question asked before
- Cost: FREE
- Time: ~50ms

**Level 3 (10%):** AI reasoning (Haiku)
- Complex/nuanced questions
- Example: "Can you recommend the best X for Y?"
- Cost: $0.0003 per query
- Time: ~2 seconds

**Customer Benefit:** "Answers customers instantly, 24/7, even at 3am."

### 3. Smart Escalation (The Safety Net)
Detects when customer needs human help:

**Escalation Triggers:**
- Explicit: "I need to speak to a human"
- Frustrated: CAPS, angry words, repetition
- Outside knowledge: Can't find answer on website
- Complexity: "I have a unique situation..."
- Policy: Questions requiring judgment calls

**Escalation Flow:**
1. Bot detects escalation need
2. Sends email to business owner with full conversation history
3. Business responds via email
4. Customer gets response

**Customer Benefit:** "Never gets stuck in chatbot hell. Real human when needed."

### 4. Embeddable Chat Widget (The Interface)
- Beautiful chat bubble on business website
- Matches business branding (colors, logo)
- Responsive (mobile + desktop)
- Fast loading (<100kb)
- One-line embed code

**Customization Options:**
- Brand colors (primary, secondary)
- Position (bottom-right, bottom-left)
- Welcome message ("Hi! How can we help?")
- Avatar (business logo or photo)
- Chat bubble text ("Chat with us!")
- Business hours display (optional)

**Embed Code:**
```html
<script src="https://widget.kbot.io/chat.js" 
        data-key="YOUR_WIDGET_KEY"></script>
```

**Customer Benefit:** "Looks professional, matches your brand, works everywhere."

### 5. Conversation History (The Memory)
- Stores every conversation
- Searchable by date, keyword, customer
- Shows what bot answered vs escalated
- Export to CSV
- Retained for 90 days (Tier 1)

**Dashboard View:**
- List of all conversations (newest first)
- Filter: Escalated / Resolved / Active
- Search: Find conversations by keyword
- Click conversation → See full transcript
- Each message shows: timestamp, source

**Customer Benefit:** "See what customers are asking. Improve over time."

### 6. Usage Analytics (The Insights)
**Metrics Dashboard:**
- Messages this month
- Resolved automatically (%)
- Escalated to human (%)
- Avg response time
- Cost this month
- Time saved (vs manual)

**Breakdown by Source:**
- Website content (%)
- Cached responses (%)
- AI reasoning (%)
- Escalated (%)

**Top Questions List:**
Shows the 10 most frequently asked questions

**Customer Benefit:** "See ROI immediately. Know what customers care about."

### 7. Unlimited Conversations (The Value)
- No per-message charges
- No conversation limits
- No "overage fees"
- Flat $19/month, period

**Fair Use Policy:**
- Reasonable use: Up to 10,000 messages/month
- If you hit 10k, we'll celebrate with you!
- Then discuss Enterprise plan

**Customer Benefit:** "Never worry about bill shock. Budget with confidence."

### 8. Security & Compliance (The Trust)
**What's Included:**
- Blockchain data storage (ICP)
- End-to-end encryption
- PII masking in logs
- Audit trail of all conversations
- GDPR-compliant data export
- No data sold to third parties

**Security Features:**
- Connection strings encrypted
- Audit log (who accessed what, when)
- PII automatically redacted in exports
- Rate limiting (prevent abuse)
- Content validation (no injection attacks)

**Compliance:**
- GDPR: Data export on request
- CCPA: Do Not Sell compliance
- Data retention: 90 days (customizable)
- Right to deletion honored

**Customer Benefit:** "Your data is safe. Your customers' privacy protected."

### 9. 5-Minute Setup (The Speed)
**Onboarding Flow:**
1. Sign up (email, password) - 30 seconds
2. Enter business details (name, website, email) - 1 minute
3. Customize widget (colors, greeting, logo) - 2 minutes
4. Website auto-scrape - 1-2 minutes
5. Get embed code & test - 30 seconds

**Total Time:** ~5 minutes  
**Then:** Test chat widget → Go live!

**Customer Benefit:** "Live in minutes, not weeks. No IT team required."

### 10. Customer Service OS (The Brain)
Pre-built customer service personality:
- Trained on 1000s of real support conversations
- Handles common patterns automatically
- Sounds professional, not robotic

**Built-in Patterns:**
- Greetings: "Hi! How can I help?"
- Thanks: "You're welcome! Anything else?"
- Apologies: "I'm sorry about that..."
- Clarification: "Just to make sure I understand..."
- Escalation: "Let me connect you with the team!"
- Closing: "Have a great day!"

**Tone Calibration:**
- Professional but friendly
- Helpful, never pushy
- Admits when unsure
- Never makes up information
- Matches business tone (learns over time)

**Customer Benefit:** "Sounds like your best employee, not a robot."

### 11. Response Caching (The Efficiency)
- Remembers previous answers
- Instantly retrieves for repeat questions
- Reduces AI calls by 30-40%
- Saves money + faster responses

**How It Works:**
1. First time: Search website → Find answer → Cache it
2. Second time: Same question → Cache hit! → Instant response
3. Cache expires after 1 hour (fresh info)

**What Gets Cached:**
- High-frequency questions
- AI-generated responses
- Complex answers
- NOT cached: Real-time info, personalized data

**Customer Benefit:** "Faster responses. Lower costs. Happier customers."

### 12. Email Notifications (The Alerts)
**What You Get Emailed:**
- New conversation started (optional)
- Customer escalation (always)
- Weekly usage summary
- Monthly invoice
- System alerts (downtime, issues)

**Escalation Email Format:**
```
Subject: "Customer needs help - [Business Name]"

Body:
A customer needs assistance and was escalated to you.

Conversation:
Customer: [question 1]
Bot: [response 1]
Customer: [question 2]
Bot: [response 2]
Customer: I need to speak to someone
Bot: Let me connect you with the team!

Customer email: customer@email.com (if provided)
Time: Nov 30, 2025 2:45 PM

Reply to this email to respond to the customer.
```

**Customer Benefit:** "Never miss an important customer request."

### 13. Mobile Responsive (The Access)
- Chat widget works on mobile
- Dashboard works on mobile
- Same experience everywhere
- Touch-optimized

**Customer Side (Chat Widget):**
- Full-screen on mobile
- Large tap targets
- Keyboard-friendly
- Quick responses work
- File upload (if needed)

**Business Side (Dashboard):**
- View conversations on phone
- Check analytics on tablet
- Respond to escalations anywhere
- Mobile-first design

**Customer Benefit:** "Manage your AI from anywhere. So can your customers."

### 14. Automatic Website Updates (The Freshness)
- Re-scrapes website weekly
- Detects content changes
- Updates knowledge automatically
- Email notification of changes

**How It Works:**
- Every Sunday at 2am: Re-scrape website
- Compare content hashes
- If changed: Update knowledge base
- Email: "Your website was updated, KBOT learned!"

**Manual Trigger:**
- Dashboard button: "Refresh Website"
- Use when: You updated website
- KBOT re-scrapes immediately
- Shows progress bar

**Customer Benefit:** "Set it and forget it. Always up-to-date."

---

## TECHNICAL STACK

### Frontend
- **Framework:** React 18+
- **Styling:** Tailwind CSS
- **State Management:** React Context
- **HTTP Client:** Fetch API
- **Hosting:** Vercel (FREE)
- **Build:** Vite

### Backend
- **Framework:** Flask (Python)
- **Database:** PostgreSQL
- **Auth:** JWT (PyJWT)
- **Payment:** Stripe (Python SDK)
- **Hosting:** DigitalOcean Droplet ($24/month)
- **Web Server:** Gunicorn + Nginx

### Blockchain (ICP)
- **Language:** Rust
- **Framework:** IC CDK (Canister Development Kit)
- **WASM Target:** wasm32-unknown-unknown
- **Storage:** StableBTreeMap (stable memory)
- **Canister Tool:** dfx

### External APIs
- **LLM:** Anthropic Claude Haiku
- **Web Scraping:** Jina AI
- **Email:** SendGrid or Mailgun
- **Payments:** Stripe

---

## FILES NEEDED

### CRITICAL FILES YOU MUST CREATE

#### Frontend (React)
```
src/
├─ pages/
│  ├─ Signup.tsx
│  ├─ Login.tsx
│  ├─ Dashboard.tsx
│  ├─ Settings.tsx
│  └─ LandingPage.tsx
│
├─ components/
│  ├─ ChatWidget.tsx (preview/tester)
│  ├─ MetricsCard.tsx
│  ├─ ConversationList.tsx
│  ├─ ColorPicker.tsx
│  ├─ Navigation.tsx
│  └─ WidgetCodeBlock.tsx
│
├─ api/
│  ├─ auth.ts (login/signup)
│  ├─ kbot.ts (conversations, config)
│  └─ stripe.ts (checkout)
│
├─ hooks/
│  ├─ useAuth.ts
│  └─ useConversations.ts
│
├─ App.tsx
├─ App.css
├─ index.tsx
└─ index.css

public/
├─ index.html
└─ favicon.ico

package.json
tsconfig.json
.env.local
vercel.json
```

#### Backend (Flask)
```
app/
├─ __init__.py (Flask app)
├─ models.py (SQLAlchemy)
├─ auth.py (JWT)
├─ routes.py (API endpoints)
├─ stripe_handler.py (webhooks)
├─ icp_client.py (Candid calls)
└─ database.py (PostgreSQL)

migrations/
├─ env.py
└─ versions/
   └─ 001_initial_schema.py

tests/
├─ test_auth.py
├─ test_api.py
└─ test_stripe.py

requirements.txt
Dockerfile
docker-compose.yml
.env.local
.env.production
main.py
wsgi.py
```

#### Rust/WASM (WIDGET Canister)
```
Cargo.toml
dfx.json

src/
├─ lib.rs
├─ widget.rs
└─ types.rs

public/
└─ chat.js (CRITICAL!)

Candid/
└─ widget.did
```

#### Rust/WASM (KIP-KBOT Canister)
```
Cargo.toml
dfx.json

src/
├─ lib.rs
├─ types.rs
│
├─ core/
│  ├─ manager.rs
│  ├─ orchestrator.rs
│  ├─ intelligence.rs
│  ├─ customer_service_os.rs
│  ├─ scraper.rs
│  ├─ escalation.rs
│  ├─ http.rs
│  ├─ conversations.rs
│  ├─ cache.rs
│  └─ analytics.rs
│
├─ security/
│  ├─ pii_handler.rs
│  ├─ audit_log.rs
│  └─ safety.rs
│
└─ ops/
   ├─ rate_limit.rs
   ├─ heap_manager.rs
   ├─ widget.rs
   └─ onboarding.rs

Candid/
└─ kip_kbot.did
```

### CRITICAL FILES YOU DIDN'T KNOW YOU NEEDED

#### chat.js (The Widget)
The actual JavaScript file served by WIDGET canister and embedded on customer websites:

```javascript
(function() {
  const widgetKey = new URLSearchParams(
    document.currentScript.src.split('?')[1]
  ).get('key');

  const bubble = document.createElement('div');
  bubble.id = 'kbot-widget';
  bubble.innerHTML = `
    <div id="kbot-chat-widget">
      <div id="kbot-messages"></div>
      <input id="kbot-input" placeholder="Ask us anything...">
      <button id="kbot-send">Send</button>
    </div>
  `;

  fetch(`https://widget-canister/get_widget_config?key=${widgetKey}`)
    .then(r => r.json())
    .then(config => {
      // Apply branding
      applyBranding(bubble, config);
      
      // Wire up message handler
      document.getElementById('kbot-send').onclick = () => {
        const msg = document.getElementById('kbot-input').value;
        
        fetch(`https://kip-kbot-canister/process_message`, {
          method: 'POST',
          body: JSON.stringify({ 
            widget_key: widgetKey, 
            message: msg 
          })
        })
        .then(r => r.json())
        .then(response => {
          displayMessage(response.answer);
        });
      };
    });

  document.body.appendChild(bubble);
})();
```

#### Candid Interfaces (.did files)

**widget.did:**
```
service : {
  "http_request": (record {
    method : text;
    url : text;
    headers : vec record { text; text };
    body : vec nat8;
  }) -> (record {
    status_code : nat16;
    headers : vec record { text; text };
    body : vec nat8;
  }) query;
}
```

**kip_kbot.did:**
```
type Conversation = record {
  id : text;
  messages : vec record { 
    role : text; 
    content : text; 
    timestamp : nat64;
  };
  escalated : bool;
};

type WidgetConfig = record {
  colors : record { primary : text; secondary : text };
  greeting : text;
  position : text;
};

service : {
  "create_business": (text, text) -> (text);
  "process_message": (text, text) -> (text);
  "get_conversations": (text) -> (vec Conversation) query;
  "get_widget_config": (text) -> (WidgetConfig) query;
}
```

#### Environment Files

**.env.local (Flask):**
```
FLASK_ENV=development
DATABASE_URL=postgresql://user:pass@localhost:5432/kbot
JWT_SECRET=your-secret-key-here
ANTHROPIC_API_KEY=sk-ant-...
JINA_API_KEY=...
SENDGRID_API_KEY=...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLIC_KEY=pk_test_...
ICP_NETWORK=http://127.0.0.1:8000
```

**.env.production (Flask):**
```
FLASK_ENV=production
DATABASE_URL=postgresql://user:pass@prod.db.com:5432/kbot
JWT_SECRET=xxxxx
ANTHROPIC_API_KEY=sk-ant-...
JINA_API_KEY=...
SENDGRID_API_KEY=...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_PUBLIC_KEY=pk_live_...
ICP_NETWORK=https://icp0.io
```

**.env.local (React):**
```
REACT_APP_API_URL=http://localhost:5000
REACT_APP_STRIPE_PUBLIC_KEY=pk_test_...
```

#### dfx.json (ICP Configuration)
```json
{
  "canisters": {
    "widget": {
      "type": "rust",
      "package": "widget_canister",
      "build": ["cargo", "build", "--release", "--target", "wasm32-unknown-unknown"]
    },
    "kip_kbot": {
      "type": "rust",
      "package": "kip_kbot_canister",
      "build": ["cargo", "build", "--release", "--target", "wasm32-unknown-unknown"],
      "dependencies": ["widget"]
    }
  },
  "networks": {
    "local": {
      "bind": "127.0.0.1:8000",
      "type": "ephemeral"
    }
  }
}
```

#### Database Schema (schema.sql)
```sql
CREATE TABLE businesses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  business_name VARCHAR(255) NOT NULL,
  website_url VARCHAR(255) NOT NULL,
  stripe_customer_id VARCHAR(255),
  subscription_tier INT DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE principals (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_id UUID NOT NULL REFERENCES businesses(id),
  icp_principal TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_businesses_email ON businesses(email);
CREATE INDEX idx_principals_business_id ON principals(business_id);
```

#### Docker Files

**Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["gunicorn", "wsgi:app"]
```

**docker-compose.yml:**
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: password
      POSTGRES_DB: kbot
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  flask:
    build: .
    ports:
      - "5000:5000"
    depends_on:
      - postgres
    environment:
      DATABASE_URL: postgresql://postgres:password@postgres:5432/kbot
      FLASK_ENV: development

volumes:
  postgres_data:
```

#### Email Templates

**escalation_email.html:**
```html
<h2>Customer Needs Help - {{ business_name }}</h2>
<p><strong>Customer Email:</strong> {{ customer_email }}</p>

<h3>Conversation History:</h3>
<pre style="background: #f5f5f5; padding: 10px;">{{ conversation_history }}</pre>

<p>
  <a href="{{ dashboard_link }}" style="background: #0066cc; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
    View in Dashboard
  </a>
</p>

<p style="color: #666; font-size: 12px;">
  Received at: {{ timestamp }}
</p>
```

#### Deployment Files

**vercel.json:**
```json
{
  "buildCommand": "npm run build",
  "outputDirectory": "build",
  "env": {
    "REACT_APP_API_URL": "@api_url"
  }
}
```

**CI/CD (.github/workflows/deploy.yml):**
```yaml
name: Deploy
on:
  push:
    branches: [main]

jobs:
  deploy-flask:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to DigitalOcean
        run: |
          # Deploy script here
          
  deploy-react:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to Vercel
        run: vercel deploy --prod
```

---

## BUILD TIMELINE

### WEEK 1: INFRASTRUCTURE + CORE

#### Day 1-2: Infrastructure Setup
- [ ] Deploy WIDGET canister to ICP
- [ ] Deploy KIP-KBOT canister skeleton to ICP
- [ ] Set up Flask on DigitalOcean
- [ ] Set up PostgreSQL
- [ ] Create database schema
- [ ] Test Flask → ICP connection

#### Day 3-4: Core Modules
- [ ] Build manager.rs (session handling)
- [ ] Build customer_service_os.rs (CS OS embedded)
- [ ] Build scraper.rs (website scraping via Jina)
- [ ] Build intelligence.rs (content search)
- [ ] Test: Scrape website → Extract content

#### Day 5-7: Response System
- [ ] Build orchestrator.rs (routing logic)
- [ ] Build cache.rs (response caching)
- [ ] Build http.rs (Haiku fallback)
- [ ] Build conversations.rs (storage)
- [ ] Test: Query → Answer → Cache flow

**END OF WEEK 1:** Bot can answer questions from scraped content!

---

### WEEK 2: OPERATIONS + SECURITY

#### Day 1-2: Escalation
- [ ] Build escalation.rs (detection + email)
- [ ] Set up email service (SendGrid)
- [ ] Create escalation email template
- [ ] Test: Trigger escalation → Email sent

#### Day 3-4: Security
- [ ] Build pii_handler.rs (PII masking)
- [ ] Build audit_log.rs (access tracking)
- [ ] Build safety.rs (input/output validation)
- [ ] Build rate_limit.rs (prevent abuse)
- [ ] Test: Audit logs, rate limiting

#### Day 5-7: Business Operations
- [ ] Build widget.rs (config storage)
- [ ] Build onboarding.rs (signup flow)
- [ ] Build analytics.rs (usage tracking)
- [ ] Build heap_manager.rs (cleanup)
- [ ] Test: Full onboarding flow

**END OF WEEK 2:** Production-ready backend!

---

### WEEK 3: FRONTEND + LAUNCH

#### Day 1-3: React Dashboard
- [ ] Build Signup page
- [ ] Build Login page
- [ ] Build Dashboard (stats, conversations)
- [ ] Build Settings page (widget customization)
- [ ] Deploy to Vercel
- [ ] Test: User signup → Dashboard

#### Day 4-5: Stripe Integration
- [ ] Integrate Stripe checkout
- [ ] Build webhook handler
- [ ] Subscription management
- [ ] Test: Signup → Payment → Access granted

#### Day 6-7: Testing + Launch
- [ ] End-to-end testing (signup → chat → escalation)
- [ ] Load testing (100 concurrent messages)
- [ ] Performance testing (response times)
- [ ] Documentation
- [ ] **LAUNCH!**

**END OF WEEK 3:** LIVE! 🚀

---

## MESSAGE FLOWS

### Flow 1: Scraped Content Hit (80% of queries)

```
Customer: "What are your hours?"
    ↓
Widget → KIP-KBOT.process_message(widget_key, message)
    ↓
manager.rs: Load business by widget_key
    ↓
safety.rs: Validate input ✓
    ↓
orchestrator.rs:
    ├─ Check CS OS patterns
    ├─ Pattern: "hours" → Search website
    └─ Route to intelligence.rs
    ↓
intelligence.rs:
    ├─ Search scraped content
    ├─ Found: "Mon-Fri 9am-6pm" in FAQ
    └─ Return answer
    ↓
conversations.rs: Save message
    ↓
analytics.rs: Increment counter
    ↓
Return: "We're open Mon-Fri 9am-6pm!"

TIME: ~100ms
COST: $0.000001 (FREE!)
```

### Flow 2: Cache Hit (10% of queries)

```
Customer: "Do you offer refunds?" (asked before)
    ↓
orchestrator.rs:
    ├─ Check cache.get("do you offer refunds?")
    ├─ CACHE HIT! ✓
    └─ Return cached response
    ↓
analytics.rs: cache_hits++
    ↓
Return: "Yes, we offer 30-day refunds..."

TIME: ~50ms
COST: $0.000001 (FREE!)
```

### Flow 3: Haiku Fallback (10% of queries)

```
Customer: "Can you recommend a good product for X?"
    ↓
orchestrator.rs:
    ├─ Not in CS OS patterns
    ├─ Not in scraped content (specific enough)
    ├─ Not in cache
    └─ Route to Haiku
    ↓
intelligence.rs:
    ├─ Build context from scraped pages
    └─ Pass to http.rs
    ↓
http.rs:
    ├─ Call Anthropic Haiku
    ├─ Prompt: "You are CS assistant for [BUSINESS]. 
    │          Context: [scraped content]. Answer: [question]"
    └─ Return response
    ↓
cache.rs: Cache response (TTL 1 hour)
    ↓
conversations.rs: Save
    ↓
analytics.rs: haiku_calls++
    ↓
Return: Haiku's answer

TIME: ~2 seconds
COST: ~$0.0003 (cheap!)
```

### Flow 4: Escalation

```
Customer: "I need to speak to a human"
    ↓
orchestrator.rs:
    ├─ customer_service_os.rs detects escalation
    └─ Route to escalation.rs
    ↓
escalation.rs:
    ├─ Capture conversation history
    ├─ HTTP outcall to email service
    ├─ Send email to business owner:
    │   "Customer needs help: [conversation]"
    └─ Mark conversation.escalated = true
    ↓
Return: "Let me connect you with the team. 
         Someone will reach out shortly!"

TIME: ~1 second
COST: ~$0.001 (email API)
```

---

## COST BREAKDOWN

### Infrastructure Costs

| Item | Cost | Notes |
|------|------|-------|
| Flask DO Droplet | $24/month | 1GB RAM, enough for 1000+ customers |
| ICP Cycles | ~$5/month | 17 modules + storage |
| Domain | ~$1/month | kbot.zotiak.ai |
| PostgreSQL | Included | On DigitalOcean droplet |
| **Total** | **~$30/month** | **Break-even at 2 customers** |

### Per-Business Costs

| Item | Cost | Notes |
|------|------|-------|
| 80% scraped/cached | FREE | No external API calls |
| 10% Haiku calls | ~$0.05 | 100 calls × $0.0005 per call |
| 10% escalation emails | ~$0.05 | ~1 email per day |
| **Total** | **~$0.10/month** | **Per business** |

### Revenue vs Cost

| Customers | Revenue | Cost | Profit | Margin |
|-----------|---------|------|--------|--------|
| 1 | $19 | $30 | -$11 | -58% |
| 2 | $38 | $31 | $7 | 18% |
| 10 | $190 | $31 | $159 | 84% |
| 50 | $950 | $35 | $915 | 96% |
| 100 | $1,900 | $40 | $1,860 | 98% |
| 500 | $9,500 | $70 | $9,430 | 99% |
| 1,000 | $19,000 | $100 | $18,900 | 99.5% |

**Break-even:** 2 customers  
**Profitability threshold:** 3+ customers  
**99.5% margin at 1000 customers**

---

## DEPLOYMENT CHECKLIST

### Technical Checklist

#### Canisters
- [ ] WIDGET canister deployed and serving chat.js
- [ ] KIP-KBOT canister with all 17 modules working
- [ ] Candid interfaces (.did files) published
- [ ] Local testing passes

#### Backend
- [ ] Flask endpoints all functional
- [ ] JWT auth working
- [ ] PostgreSQL schema created
- [ ] Stripe webhook handling
- [ ] Email service integrated
- [ ] ICP Candid calls working

#### Frontend
- [ ] React app builds without errors
- [ ] Signup flow works end-to-end
- [ ] Dashboard loads and displays data
- [ ] Settings page saves customizations
- [ ] Mobile responsive
- [ ] Deployed to Vercel

#### Integration
- [ ] User signup → Business created in PostgreSQL
- [ ] Business → Principal created on ICP
- [ ] Website scraping works
- [ ] Chat messages processed correctly
- [ ] Escalations send emails
- [ ] Analytics tracked

### Business Checklist

#### Content
- [ ] Landing page copy
- [ ] Feature descriptions
- [ ] Pricing page
- [ ] FAQ content
- [ ] Terms of Service
- [ ] Privacy Policy

#### Legal
- [ ] Data Processing Agreement (GDPR)
- [ ] Terms reviewed by lawyer
- [ ] Privacy policy compliant

#### Operations
- [ ] Monitoring alerts set up
- [ ] Backup strategy implemented
- [ ] Support email created
- [ ] Customer onboarding docs
- [ ] Runbook for common issues

#### First Customer
- [ ] Zotiak itself (dogfooding)
- [ ] Test all features
- [ ] Document workflow
- [ ] Capture testimonial
- [ ] Create case study

---

## WHAT YOU'RE NOT BUILDING (YET)

### Tier 2 Features (Later)
- Database query integration
- Zendesk integration
- Knowledge base uploads
- Team access (multiple users)
- Business hours awareness
- Advanced routing rules

### Tier 3 Features (Much Later)
- Refund processing
- Order modifications
- Write operations to customer databases
- Payment integrations
- Inventory management
- Multi-location support

### Admin Dashboard (Post-Launch)
- Separate ADMIN-DB canister
- Advanced analytics for Brent
- CS OS update management
- Cycle monitoring
- System health dashboard

---

## COMPETITIVE ADVANTAGES

| Aspect | Competitors | KBOT |
|--------|-------------|------|
| Setup time | 2 hours - 1 week | 5 minutes |
| Price per seat | $74-395/month | $19/month flat |
| Website learning | Manual training | Auto-learns |
| Data ownership | Vendor lock-in | Blockchain (yours) |
| AI quality | Basic (per-message) | Contextual + smart |
| Escalation | Dumb routing | Sentiment-aware |

---

## SUCCESS METRICS

### Technical
- [ ] 80% of queries answered from scraped content
- [ ] 30-40% reduction in Haiku calls via caching
- [ ] Response time <2 seconds (p95)
- [ ] 99.9% uptime

### Business
- [ ] 10 customers by month 1
- [ ] 50 customers by month 3
- [ ] $5,500/month MRR by month 3
- [ ] 5-star reviews on Trust Pilot

### Product
- [ ] NPS > 50
- [ ] <5% churn rate
- [ ] 20+ conversations per customer/month
- [ ] 70%+ escalation rate

---

## SALES PITCH

**Hero:** "AI Customer Support That Actually Understands Your Business"

**Subheader:** "Stop losing customers to bad chatbots. KBOT learns from your website and answers questions like your best employee would."

**Features:**
- ✅ Live in 5 minutes (not 5 days)
- ✅ Auto-learns from your website
- ✅ Sounds like YOUR business, not a robot
- ✅ Smart escalation (never leaves customers stuck)
- ✅ Blockchain-powered (you own your data)
- ✅ $19/month (not $19/seat)

**Comparison:**
| Feature | Tidio | Intercom | KBOT |
|---------|-------|----------|------|
| Setup time | 2 hrs | 1 week | 5 min |
| Website learning | ❌ | Manual | Auto |
| Price | $29+ | $74+/seat | $19 |
| Blockchain | ❌ | ❌ | ✅ |
| Smart escalation | Basic | Advanced | AI |

**Use Cases:**
- 🏋️ Gyms: "What are your membership plans?"
- 🍕 Restaurants: "What are your hours tonight?"
- 🔧 Home Services: "How much for emergency service?"
- 💼 B2B Services: "What's your pricing?"

---

## NEXT STEPS

1. **Week 1:** Deploy infrastructure, build core modules
2. **Week 2:** Build operations & security
3. **Week 3:** Build frontend, integrate Stripe, launch
4. **Week 4:** Get first paying customer
5. **Month 2:** Iterate based on feedback
6. **Month 3:** Plan Tier 2 features

---

## CONTACT & SUPPORT

- **Founder:** Brent
- **Product:** KBOT Tier 1 MVP
- **Status:** Ready to Build
- **Timeline:** 2-3 weeks to launch

🔥 **Let's build this thing!**
