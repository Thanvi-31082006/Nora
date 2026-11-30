import os
import re
import uuid
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Nora - Voice Civic Assistant")

# Simple in-memory list of civic complaints
TICKETS = [
    {
        "id": "NORA-101",
        "speech": "Main Road Vizianagaram lo street light 3 days nunchi panicheyatledu",
        "department": "Street Lighting & Electrical",
        "location": "Main Road, Vizianagaram",
        "priority": "High",
        "time": "10:15 AM",
    }
]


class VoiceRequest(BaseModel):
    transcript: str
    language: str = "en-IN"


def analyze_speech(text: str) -> dict:
    """Finds the right municipal department, location, and priority from spoken words."""
    clean_text = text.strip()
    lower = clean_text.lower()

    # 1. Match department using simple keywords (English, Telugu, Hindi)
    if any(w in lower for w in ["light", "pole", "dark", "power", "current", "deepam", "bijli"]):
        department = "Street Lighting & Electrical"
    elif any(w in lower for w in ["water", "pipe", "leak", "drain", "sewage", "neellu", "paani"]):
        department = "Water Supply & Drainage"
    elif any(w in lower for w in ["road", "pothole", "pit", "guntalu", "sadak", "gaddha"]):
        department = "Roads & Infrastructure"
    elif any(w in lower for w in ["garbage", "trash", "waste", "clean", "chetha", "kachra"]):
        department = "Sanitation & Waste Management"
    else:
        department = "General Civic Helpdesk"

    # 2. Check priority
    urgent_words = ["urgent", "danger", "accident", "spark", "flood", "3 days", "week", "emergency"]
    priority = "High" if any(w in lower for w in urgent_words) else "Normal"

    # 3. Extract location if mentioned after words like near/at/in/lo/deggara/ke paas
    location = "Ward 12, Vizianagaram"
    match = re.search(r"(?:at|near|in|lo|deggara|ke paas)\s+([a-zA-Z0-9\s]{3,30})", clean_text, re.I)
    if match:
        found = match.group(1).strip(" .,!?")
        if len(found) >= 3:
            location = found.title()

    return {
        "id": f"NORA-{uuid.uuid4().hex[:4].upper()}",
        "speech": clean_text,
        "department": department,
        "location": location,
        "priority": priority,
        "time": datetime.now().strftime("%I:%M %p"),
    }


@app.get("/api/tickets")
def get_tickets():
    return {"tickets": TICKETS}


@app.post("/api/speak")
def create_ticket(data: VoiceRequest):
    ticket = analyze_speech(data.transcript)
    TICKETS.insert(0, ticket)

    reply = (
        f"Complaint registered. Ticket ID {ticket['id']}. "
        f"Sent to {ticket['department']} for {ticket['location']}."
    )
    return {"ticket": ticket, "reply": reply}


@app.get("/", response_class=HTMLResponse)
def home_page():
    wispr_key = "Set" if os.getenv("WISPR_FLOW_API_KEY") else "key not set"
    llm_key = "Set" if os.getenv("LLM_API_KEY") else "key not set"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Nora — Voice Civic Assistant</title>
  <style>
    body {{
      font-family: Arial, sans-serif;
      background: #0f172a;
      color: #f8fafc;
      max-width: 720px;
      margin: 0 auto;
      padding: 24px 16px;
    }}
    .box {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 20px;
      margin-bottom: 18px;
    }}
    h1 {{ margin: 0 0 6px; font-size: 26px; }}
    p.sub {{ margin: 0 0 18px; color: #94a3b8; font-size: 14px; }}
    .controls {{ text-align: center; }}
    select {{
      background: #0f172a;
      color: #fff;
      border: 1px solid #475569;
      padding: 8px 12px;
      border-radius: 8px;
      margin-bottom: 14px;
    }}
    button.mic {{
      background: #2563eb;
      color: #fff;
      border: none;
      border-radius: 999px;
      padding: 15px 30px;
      font-size: 16px;
      font-weight: bold;
      cursor: pointer;
    }}
    button.mic.active {{ background: #dc2626; }}
    .output {{
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      margin-top: 16px;
      text-align: left;
      font-size: 14px;
      min-height: 45px;
    }}
    .samples {{
      margin-top: 14px;
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .sample-btn {{
      background: #0f172a;
      color: #cbd5e1;
      border: 1px solid #475569;
      border-radius: 6px;
      padding: 7px 10px;
      font-size: 12px;
      cursor: pointer;
    }}
    .sample-btn:hover {{ border-color: #60a5fa; color: #fff; }}
    .ticket {{
      background: #0f172a;
      border-left: 4px solid #22c55e;
      border-radius: 8px;
      padding: 12px 14px;
      margin-top: 10px;
    }}
    .ticket-head {{
      display: flex;
      justify-content: space-between;
      font-weight: bold;
      color: #4ade80;
      font-size: 14px;
    }}
    .ticket-text {{ margin: 6px 0; font-size: 14px; }}
    .ticket-info {{ font-size: 12px; color: #94a3b8; }}
    .footer {{ font-size: 12px; color: #94a3b8; text-align: center; }}
  </style>
</head>
<body>
  <h1>Nora</h1>
  <p class="sub">Speak your civic complaint in your language. No forms needed.</p>

  <div class="box controls">
    <select id="lang">
      <option value="en-IN">English (India)</option>
      <option value="te-IN">Telugu (తెలుగు)</option>
      <option value="hi-IN">Hindi (हिन्दी)</option>
    </select>
    <br />
    <button id="micBtn" class="mic" onclick="startListening()">Tap &amp; Speak</button>
    <div id="status" style="margin-top:10px; font-size:13px; color:#94a3b8;">
      Click the button and speak your issue
    </div>

    <div id="output" class="output">Your spoken words will show here...</div>

    <div style="text-align:left; margin-top:14px; font-size:12px; color:#94a3b8;">
      Or click a quick voice example:
      <div class="samples">
        <button class="sample-btn" onclick="sendVoice('RTC Complex deggara street light panicheyatledu')">
          Streetlight out (Telugu-Mix)
        </button>
        <button class="sample-btn" onclick="sendVoice('Urgent water pipe leak near Gandhi Park')">
          Water pipe leak (English)
        </button>
        <button class="sample-btn" onclick="sendVoice('Station Road ke paas garbage pile not cleaned')">
          Garbage issue (Hinglish)
        </button>
      </div>
    </div>
  </div>

  <div class="box">
    <h3 style="margin:0 0 8px;">Registered Civic Complaints</h3>
    <div id="ticketList"></div>
  </div>

  <div class="footer">
    Optional keys &mdash; WISPR_FLOW_API_KEY: <b>{wispr_key}</b> | LLM_API_KEY: <b>{llm_key}</b>
  </div>

  <script>
    function speakOut(text) {{
      if ('speechSynthesis' in window) {{
        window.speechSynthesis.cancel();
        const msg = new SpeechSynthesisUtterance(text);
        msg.lang = 'en-IN';
        window.speechSynthesis.speak(msg);
      }}
    }}

    async function sendVoice(text) {{
      document.getElementById('output').innerHTML = '<b>You said:</b> "' + text + '"';
      document.getElementById('status').innerText = 'Creating ticket...';

      const res = await fetch('/api/speak', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{
          transcript: text,
          language: document.getElementById('lang').value
        }})
      }});
      const data = await res.json();

      document.getElementById('output').innerHTML =
        '<b>You said:</b> "' + text + '"<br><span style="color:#93c5fd;"><b>Nora:</b> ' + data.reply + '</span>';
      document.getElementById('status').innerText = 'Done!';
      speakOut(data.reply);
      loadTickets();
    }}

    function startListening() {{
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRec) {{
        alert('Use Chrome/Edge for mic input, or click one of the sample buttons below.');
        return;
      }}
      const rec = new SpeechRec();
      rec.lang = document.getElementById('lang').value;
      const btn = document.getElementById('micBtn');
      btn.classList.add('active');
      document.getElementById('status').innerText = 'Listening... Speak now.';

      rec.onresult = (e) => {{
        btn.classList.remove('active');
        sendVoice(e.results[0][0].transcript);
      }};
      rec.onerror = () => {{
        btn.classList.remove('active');
        document.getElementById('status').innerText = 'Mic stopped. Try again or click a sample button.';
      }};
      rec.onend = () => btn.classList.remove('active');
      rec.start();
    }}

    async function loadTickets() {{
      const res = await fetch('/api/tickets');
      const data = await res.json();
      document.getElementById('ticketList').innerHTML = data.tickets.map(t => `
        <div class="ticket">
          <div class="ticket-head">
            <span>${{t.id}} &middot; ${{t.department}}</span>
            <span>${{t.priority}}</span>
          </div>
          <div class="ticket-text">"${{t.speech}}"</div>
          <div class="ticket-info">Location: ${{t.location}} | Time: ${{t.time}}</div>
        </div>
      `).join('');
    }}

    loadTickets();
  </script>
</body>
</html>
"""
