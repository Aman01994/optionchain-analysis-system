# QUICK START GUIDE

## 5-Minute Setup

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Setup Environment
```bash
cp .env.example .env
# Edit .env with your Supabase credentials
```

### Step 3: Verify Setup
```bash
python test_setup.py
```

Expected output:
```
✓ PASS - File Structure
✓ PASS - Environment Variables
✓ PASS - Dependencies
✓ PASS - Main Module
✓ PASS - Database Connection

Results: 6/6 tests passed
🎉 All tests passed! Ready to run pipeline.
```

### Step 4: Integrate with Fyers

Edit `integration_example.py` and update:

```python
# Your existing login function
def login():
    """Replace with your working login code"""
    # Must return: {"access_token": "...", "refresh_token": "..."}
    pass

# Your Fyers client factory
def create_fyers_client(access_token: str):
    """Replace with your client initialization code"""
    # Must return initialized Fyers client
    pass

# Your symbols to track
SYMBOLS = [
    "NSE:SBIN-EQ",
    "NSE:ABCAPITAL-EQ",
]
```

### Step 5: Run Pipeline
```bash
python integration_example.py
```

Expected output:
```
🚀 Starting Fyers Option Chain Pipeline
✓ Connected to Supabase
✓ Tables created/verified
⚡ No token found. Calling login()...
✓ New token obtained and stored
📊 Fetching NSE:SBIN-EQ (attempt 1/3)
✓ NSE:SBIN-EQ fetched successfully
✓ Parsed 20 strikes
✓ Stored data for NSE:SBIN-EQ (20 rows)
⏱ Waiting 3 seconds before next symbol...
```

---

## Core Concepts

### Token Management
- **Auto-stored** in `fyers_tokens` table
- **6-hour validity** (refreshes automatically when expired)
- **UPSERT pattern** (only 1 active token at a time)

### Data Flow
```
Login → Store Token
   ↓
Get Token → Validate → Refresh if needed
   ↓
For each symbol:
  ├─ Fetch Option Chain
  ├─ Parse CE/PE data
  ├─ Consolidate by strike
  ├─ Batch insert to DB
  └─ Wait 3 seconds
```

### Database Tables

**fyers_tokens**
```
id | access_token | refresh_token | created_at | expires_at
```

**option_chain_data**
```
symbol | strike_price | call_oi | put_oi | call_volume | put_volume | underlying_price | timestamp
```

---

## Important Features

✅ **3-second delay** between symbols (not per cycle)
✅ **Retry logic** (3 attempts max)
✅ **Auto-refresh tokens** (no manual intervention)
✅ **Batch insert** (efficient database writes)
✅ **Comprehensive logging** (console + file)
✅ **Error handling** (graceful continuation)
✅ **Unique constraint** (no duplicate data)

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'psycopg2'"
```bash
pip install -r requirements.txt
```

### "psycopg2.OperationalError: could not connect to server"
- Check SUPABASE_HOST in .env
- Verify Supabase credentials
- Test connection: `psql -h host -U user -d db`

### "No token found. Calling login()"
- This is normal on first run
- Verify login() returns `{"access_token": "...", "refresh_token": "..."}`

### "Option chain data not being stored"
- Check `option_chain.log` for errors
- Verify `option_chain_data` table exists: `\d option_chain_data`
- Ensure UNIQUE constraint not violated

---

## Production Deployment

### System Service (Linux)
```ini
[Unit]
Description=Fyers Option Chain Pipeline
After=network.target

[Service]
Type=simple
User=trading
WorkingDirectory=/home/trading/fyers_pipeline
ExecStart=/usr/bin/python3 integration_example.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Docker (Optional)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "integration_example.py"]
```

### Monitoring
```bash
# Monitor logs
tail -f option_chain.log

# Check database size
SELECT COUNT(*) FROM option_chain_data;

# Latest data
SELECT * FROM option_chain_data ORDER BY created_at DESC LIMIT 5;
```

---

## Performance Notes

- **Insert rate:** ~100-500 rows/min (depends on symbol count)
- **Memory:** ~50-100MB per process
- **CPU:** Minimal (mostly idle, waiting for API)
- **Network:** ~50-100KB/min per symbol

---

## Security

1. **Never commit .env** (already in .gitignore)
2. **Rotate tokens** regularly (auto-handled, 6-hour expiry)
3. **Use strong DB passwords** (Supabase generates strong ones)
4. **Monitor logs** for unauthorized access
5. **Enable Supabase RLS** for additional protection

---

## Next Steps

1. ✅ Run `test_setup.py` to verify environment
2. ✅ Integrate your login() function
3. ✅ Run `integration_example.py`
4. ✅ Monitor logs: `tail -f option_chain.log`
5. ✅ Query data from `option_chain_data` table
6. ✅ Build analytics/alerts on top

---

## File Reference

| File | Purpose |
|------|---------|
| `main.py` | Core pipeline (DatabaseManager, TokenManager, etc.) |
| `integration_example.py` | Integration template + main entry point |
| `test_setup.py` | Validation script to verify setup |
| `.env.example` | Environment template |
| `.env` | Your actual credentials (git-ignored) |
| `requirements.txt` | Python dependencies |
| `README.md` | Full documentation |
| `option_chain.log` | Application logs (auto-created) |

---

## Common Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Test setup
python test_setup.py

# Run pipeline
python integration_example.py

# Stop pipeline (Ctrl+C)
# Process logs
python -c "from main import *; import logging; logging.basicConfig(level=logging.DEBUG)"

# Query recent data
# psql -h host -U user -d db -c "SELECT * FROM option_chain_data ORDER BY created_at DESC LIMIT 10;"

# Count rows
# psql -h host -U user -d db -c "SELECT COUNT(*) FROM option_chain_data;"
```

---

## Emergency Recovery

**Process crashed?**
```bash
# Check logs
tail -100 option_chain.log

# Restart
python integration_example.py
```

**Database locked?**
```bash
# This shouldn't happen with our UPSERT logic
# Contact Supabase support if persistent
```

**Token expired?**
```bash
# System handles automatically
# If stuck, manually delete old token:
# DELETE FROM fyers_tokens;
```

---

**Version:** 1.0.0 | **Updated:** April 28, 2026
