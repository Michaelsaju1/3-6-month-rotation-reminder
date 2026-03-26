# Birthday Text Reminder

Sends you an SMS when it's someone's birthday, based on your **Google Contacts**. Only contacts with a birthday set will trigger a reminder — nothing is made up.

The text message format: **"It is [Name]'s birthday!"**

## Setup

### 1. Google Contacts API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable the **People API**
3. Go to **Credentials** → Create **OAuth 2.0 Client ID** (Desktop app)
4. Download the JSON and save it as `credentials.json` in this directory

### 2. Twilio (for SMS)

1. Sign up at [twilio.com](https://www.twilio.com/)
2. Get your Account SID, Auth Token, and a phone number
3. Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. First run (authenticates with Google)

```bash
python birthday_reminder.py --dry-run
```

This opens a browser to authorize access to your contacts. After that, a `token.json` is saved so future runs don't need the browser.

## Daily automation (cron)

Add a cron job to run every morning:

```bash
crontab -e
```

Add this line (runs at 8 AM daily):

```
0 8 * * * cd /path/to/this/repo && /path/to/python birthday_reminder.py
```

Make sure the cron environment has access to the `.env` file and `token.json`.
