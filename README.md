# Rana Mahmod Weekly Content Calendar

Automatically generate a full 7-day social media content plan every Sunday — complete with topics, captions, hashtags, and posting times — then log it to Google Sheets and email the summary to your client.

---

## What It Does

1. Reads your client profile from `client_profile.json`
2. Generates 7 content ideas for the coming week (one per day)
3. For each day: topic, angle, platform, hook, full caption draft, hashtags, posting time, and content format (Reel / Carousel / Static / Story)
4. Logs every row to a Google Sheet
5. Sends a formatted summary email via Gmail API
6. Saves `weekly_calendar_log.json` locally
7. Runs automatically every Sunday at 8:00 AM using the `schedule` library

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/ranamahmod/label-ai-weekly-content-calendar.git
cd label-ai-weekly-content-calendar
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Your API key from the AI provider console |
| `GOOGLE_SHEET_ID` | Sheet ID from your Google Sheet URL |
| `GMAIL_SENDER` | Gmail address sending the email |
| `GMAIL_RECIPIENT` | Gmail address receiving the summary |

### 4. Add Google credentials

Download a Service Account JSON key from Google Cloud Console. Save it as `credentials.json` in the project root. Enable both the **Google Sheets API** and **Gmail API**. Share the Sheet with the service account email.

---

## Filling in client_profile.json

| Field | Description |
|---|---|
| `niche` | The client's main topic or industry |
| `target_audience` | Who the content is for |
| `platforms` | List of active platforms |
| `brand_tone` | Adjectives describing the brand voice |
| `weekly_content_goals` | Types of posts needed each week |

Example:

```json
{
  "niche": "AI automation for small businesses",
  "target_audience": "Filipino entrepreneurs and VAs aged 22-45",
  "platforms": ["Instagram", "Facebook", "TikTok", "LinkedIn"],
  "brand_tone": "warm, educational, empowering",
  "weekly_content_goals": [
    "1 educational post",
    "2 reels",
    "1 carousel",
    "1 testimonial post",
    "2 engagement posts"
  ]
}
```

---

## Running the Agent

**Run immediately (one-time):**

```bash
python main.py --now
```

**Run on Sunday schedule (keeps running in background):**

```bash
python main.py
```

The scheduler checks every 60 seconds and fires the job every Sunday at 08:00 AM.

---

## How to Schedule Every Sunday Automatically

**Option A — Keep the script running in a terminal session:**

```bash
nohup python main.py &
```

**Option B — Use a cron job (Linux/macOS):**

```bash
crontab -e
# Add this line:
0 8 * * 0 cd /path/to/project && /path/to/.venv/bin/python main.py --now
```

**Option C — Use a Windows Task Scheduler XML** pointing to `python main.py --now` every Sunday at 8:00 AM.

---

## Example 7-Day Calendar Output

| Day | Platform | Format | Topic | Best Time |
|---|---|---|---|---|
| Monday | Instagram | Carousel | 5 ways AI saves you time | 9:00 AM |
| Tuesday | TikTok | Reel | Day in the life with AI tools | 7:00 PM |
| Wednesday | Facebook | Static | Client testimonial spotlight | 12:00 PM |
| Thursday | LinkedIn | Static | Thought leadership: Future of work | 8:00 AM |
| Friday | Instagram | Reel | Behind the scenes of our process | 6:00 PM |
| Saturday | TikTok | Story | Poll: What's your biggest content pain? | 10:00 AM |
| Sunday | Instagram | Static | Motivational quote for entrepreneurs | 11:00 AM |

---

## Google Sheets Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable **Google Sheets API** and **Gmail API**
3. Create a Service Account and download the JSON key as `credentials.json`
4. Share your Google Sheet with the service account email (Editor access)
5. Copy the Sheet ID from the URL and add to `.env`

---

## Screenshots

> Add your own screenshots here after running the agent.

**Terminal output:**

![Terminal screenshot placeholder](https://via.placeholder.com/800x400?text=Terminal+Output)

**Google Sheet log:**

![Google Sheet placeholder](https://via.placeholder.com/800x400?text=Google+Sheet+Log)

**Email summary:**

![Email placeholder](https://via.placeholder.com/800x400?text=Email+Summary)

---

## License

MIT — see [LICENSE](LICENSE)
