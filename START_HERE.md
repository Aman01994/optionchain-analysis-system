# 🚀 START HERE - Your Fyers Option Chain Pipeline

## ⚡ 30-Second Quick Start

```bash
# 1. Copy .env template
cp .env.template .env

# 2. Edit .env with your credentials (see below)
# 3. Install packages
pip install -r requirements.txt

# 4. Validate setup
python test_setup.py

# 5. Run pipeline
python integration_example.py
```

---

## 📋 What You Need to Provide

Your `.env` file needs these values (copy from `.env.template`):

### From Your Fyers Account:
- **FY_ID**: Your Fyers login ID (e.g., `XY1234`)
- **TOTP_KEY**: 2FA secret key from Fyers settings
- **PIN**: Your login PIN (4-6 digits)

### From Fyers Developer Portal:
- **CLIENT_ID**: Your app's client ID (ends with `-100`)
- **SECRET_KEY**: Your app's secret key

### From Supabase:
- **SUPABASE_HOST**: Your project domain (e.g., `xyz.supabase.co`)
- **SUPABASE_PASSWORD**: Your database password

---

## 📍 File Reference

| File | Purpose |
|------|---------|
| `.env.template` | 📋 **START HERE** - Copy to `.env` and fill in |
| `SETUP_GUIDE.md` | 📖 Detailed setup instructions & troubleshooting |
| `QUICKSTART.md` | ⚡ Quick reference guide |
| `integration_example.py` | 🔧 Your login + pipeline runner |
| `main.py` | 🏗️ Core pipeline code (don't edit) |
| `test_setup.py` | ✅ Validation script |
| `requirements.txt` | 📦 All dependencies |
| `README.md` | 📚 Full documentation |

---

## ✅ Step-by-Step Setup

### Step 1: Get Your Credentials

**From Fyers Account:**
```
1. Go to https://fyers.in/ → Login
2. Settings → Security → Get your TOTP key
3. Note your FY_ID and PIN
```

**From Fyers Developer Portal:**
```
1. Go to https://api.fyers.in/
2. Create/Select your app
3. Copy CLIENT_ID and SECRET_KEY
```

**From Supabase:**
```
1. Go to https://supabase.com/
2. Create project or select existing
3. Settings → Database → Get connection string
4. Extract: host, password
```

### Step 2: Create .env File

```bash
cd c:\Users\amank\Desktop\OptionChain\fyers_28-04-2026
cp .env.template .env
```

### Step 3: Edit .env

Open `.env` in your editor and fill in all the values:

```env
# Replace with YOUR values:
FY_ID=XY1234
TOTP_KEY=JBSWY3DPEBLW64TMMQ======
PIN=1234
CLIENT_ID=YOUR-CLIENT-ID-100
SECRET_KEY=YOUR-SECRET-KEY
SUPABASE_HOST=xyz.supabase.co
SUPABASE_PASSWORD=your_db_password
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

Expected: ✓ All packages installed

### Step 5: Test Setup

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
🎉 All tests passed!
```

### Step 6: Run Pipeline

```bash
python integration_example.py
```

Expected output:
```
🚀 Starting Fyers Option Chain Pipeline
  Symbols: ['NSE:SBIN-EQ', 'NSE:ABCAPITAL-EQ', 'NSE:TCS-EQ']
  Supabase: xyz.supabase.co
🔐 Starting Fyers login flow...
  Sending login OTP...
✓ OTP sent
✓ TOTP verified
✓ PIN verified
✓ Access token generated successfully
✓ Connected to Supabase
📊 Fetching NSE:SBIN-EQ (attempt 1/3)
✓ NSE:SBIN-EQ fetched successfully
✓ Parsed 20 strikes
✓ Stored data for NSE:SBIN-EQ (20 rows)
⏱ Waiting 3 seconds before next symbol...
```

---

## 🎯 What Happens Next

Once running:

1. **Every 3 seconds per symbol:**
   - Fetches latest option chain data
   - Parses CE/PE data
   - Stores in Supabase

2. **Token auto-refresh:**
   - Your token is stored in DB
   - Auto-refreshes every 6 hours
   - No manual login needed

3. **Continuous loop:**
   - Runs forever until Ctrl+C
   - Survives API errors
   - Logs everything

---

## 🔍 Monitor Your Pipeline

### Watch Logs

```bash
# Real-time log stream
tail -f option_chain.log

# Last 100 lines
tail -100 option_chain.log

# Search for errors
grep "ERROR" option_chain.log
```

### Query Database

```bash
# Count rows
psql -h your-project.supabase.co -U postgres -d postgres -c "SELECT COUNT(*) FROM option_chain_data;"

# View recent data
psql -h your-project.supabase.co -U postgres -d postgres -c "SELECT symbol, strike_price, underlying_price, timestamp FROM option_chain_data ORDER BY timestamp DESC LIMIT 5;"

# Check token status
psql -h your-project.supabase.co -U postgres -d postgres -c "SELECT * FROM fyers_tokens;"
```

---

## ⚠️ Common Issues

### Issue: "ModuleNotFoundError: No module named 'fyers_apiv3'"
**Fix:**
```bash
pip install -r requirements.txt
```

### Issue: "Missing Fyers credentials in .env"
**Fix:** Make sure `.env` exists and has all required fields:
```bash
cat .env
```

### Issue: "TOTP verification failed"
**Fix:**
- Check TOTP_KEY is correct (copy again from Fyers settings)
- Ensure system clock is synced
- Retry (TOTP expires every 30 seconds)

### Issue: "Database connection failed"
**Fix:**
- Verify SUPABASE_HOST and password
- Check internet connection
- Test manually:
  ```bash
  psql -h your-host.supabase.co -U postgres -d postgres
  ```

### Issue: "No data appearing in database"
**Fix:**
1. Check logs: `tail -f option_chain.log`
2. Verify pipeline is running
3. Check table exists: `psql -c "SELECT COUNT(*) FROM option_chain_data;"`

---

## 🛠️ Customize Your Setup

### Change Symbols

Edit `integration_example.py`:

```python
SYMBOLS = [
    "NSE:SBIN-EQ",
    "NSE:ABCAPITAL-EQ",
    "NSE:TCS-EQ",        # ← Add/remove symbols
    "NSE:INFY-EQ",
]
```

Then restart pipeline.

### Change Delay Between Symbols

In `main.py`, find and change:

```python
time.sleep(3)  # Change 3 to your desired seconds
```

### Change Token Expiry Time

In `main.py`, find `TokenManager` and change:

```python
expires_at = datetime.now() + timedelta(hours=6)  # Change 6 to hours
```

---

## 📊 What Gets Stored

### Database Table: `fyers_tokens`
```
id, access_token, refresh_token, created_at, expires_at
```
**Note**: Only 1 row at a time. Auto-refreshes every 6 hours.

### Database Table: `option_chain_data`
```
symbol, strike_price, call_oi, put_oi, call_volume, put_volume,
call_ltp, put_ltp, underlying_price, timestamp, ...
```
**Note**: One row per (symbol, strike, timestamp) combination

---

## 🚀 Production Deployment

### Run as System Service (Linux)

```ini
[Unit]
Description=Fyers Option Chain Pipeline
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/user/fyers_pipeline
ExecStart=/usr/bin/python3 integration_example.py
Restart=always
RestartSec=10
Environment="PATH=/usr/local/bin:/usr/bin"

[Install]
WantedBy=multi-user.target
```

### Run with Docker

```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "integration_example.py"]
```

### Monitor with Systemctl

```bash
# Start
sudo systemctl start fyers-pipeline

# Stop
sudo systemctl stop fyers-pipeline

# View logs
sudo journalctl -u fyers-pipeline -f
```

---

## 📞 Help & Support

1. **Setup Issues?** → Read `SETUP_GUIDE.md`
2. **How do I...?** → Check `README.md`
3. **Quick ref?** → See `QUICKSTART.md`
4. **Logs** → `tail -f option_chain.log`

---

## ✨ Next Steps

- [ ] Copy `.env.template` to `.env`
- [ ] Fill in your credentials
- [ ] Run `python test_setup.py`
- [ ] Run `python integration_example.py`
- [ ] Monitor: `tail -f option_chain.log`
- [ ] Query data from Supabase
- [ ] Build analytics on top!

---

**Status**: Ready to run! 🎉

**Questions?** Check the other `.md` files in this directory.
