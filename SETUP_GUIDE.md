# Setup Guide for Fyers Option Chain Pipeline

## Prerequisites

You need the following from your Fyers account:

### 1. Fyers Credentials
- **FY_ID**: Your Fyers ID (e.g., `XY1234`)
- **PIN**: Your login PIN (4-6 digits)
- **TOTP_KEY**: Your Time-based OTP secret key

### 2. Fyers Application Credentials
- **CLIENT_ID**: Your Fyers app client ID (ends with `-100`)
- **SECRET_KEY**: Your Fyers app secret key
- **REDIRECT_URI**: Usually `http://localhost/callback`

### 3. Supabase Credentials
- **SUPABASE_HOST**: Your Supabase project host (e.g., `xyz.supabase.co`)
- **SUPABASE_DB**: Usually `postgres`
- **SUPABASE_USER**: Usually `postgres`
- **SUPABASE_PASSWORD**: Your database password
- **SUPABASE_PORT**: Usually `5432`

---

## Step 1: Get Your TOTP Key

Your TOTP key is the secret code used for two-factor authentication. You can get it from:

1. Go to Fyers website → Account Settings → Security
2. Look for "Two Factor Authentication" section
3. The TOTP key/secret should be displayed there
4. Or if you have Google Authenticator/Authy set up, you can extract the secret

**Important**: Store this securely!

---

## Step 2: Create .env File

```bash
# From the project directory
cp .env.example .env
```

Then edit `.env` and fill in your credentials:

```env
# Fyers API Credentials (for login function)
FY_ID=XY1234
TOTP_KEY=JBSWY3DPEBLW64TMMQ======
PIN=1234
CLIENT_ID=YOUR-CLIENT-ID-100
SECRET_KEY=YOUR-SECRET-KEY
REDIRECT_URI=http://localhost/callback

# Supabase Database Credentials
SUPABASE_HOST=your-project.supabase.co
SUPABASE_DB=postgres
SUPABASE_USER=postgres
SUPABASE_PASSWORD=your_strong_password
SUPABASE_PORT=5432
```

---

## Step 3: Validate Setup

Run the test script to verify everything is configured:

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

---

## Step 4: Update Symbol List (Optional)

Edit `integration_example.py` and modify the `SYMBOLS` list:

```python
SYMBOLS = [
    "NSE:SBIN-EQ",
    "NSE:ABCAPITAL-EQ",
    "NSE:TCS-EQ",        # Add your symbols here
    "NSE:INFY-EQ",
]
```

---

## Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- pandas - Data manipulation
- psycopg2-binary - PostgreSQL/Supabase connection
- python-dotenv - Load .env file
- requests - HTTP requests
- fyers-api-v3 - Fyers API
- pyotp - OTP generation

---

## Step 6: Run Pipeline

```bash
python integration_example.py
```

Expected output:
```
🚀 Starting Fyers Option Chain Pipeline
  Symbols: ['NSE:SBIN-EQ', 'NSE:ABCAPITAL-EQ', 'NSE:TCS-EQ']
  Supabase: your-project.supabase.co
🔐 Starting Fyers login flow...
  Sending login OTP...
✓ OTP sent (request_key: 1234567890abcdef...)
  Verifying TOTP...
✓ TOTP verified (request_key: abcdef1234567890...)
  Verifying PIN...
✓ PIN verified
  Getting authorization code...
✓ Authorization code obtained
✓ Access token generated successfully
✓ Connected to Supabase
✓ Tables created/verified
✓ Token stored successfully (expires at 2026-04-28 16:15:30)
✓ Pipeline initialized
Press Ctrl+C to stop

📊 Fetching NSE:SBIN-EQ (attempt 1/3)
✓ NSE:SBIN-EQ fetched successfully
  Underlying price: 520.45
✓ Parsed 20 strikes
✓ Batch inserted 20 rows
✓ Stored data for NSE:SBIN-EQ (20 rows)
📈 NSE:SBIN-EQ: underlying=520.45, strikes=20
⏱ Waiting 3 seconds before next symbol...

📊 Fetching NSE:ABCAPITAL-EQ (attempt 1/3)
✓ NSE:ABCAPITAL-EQ fetched successfully
  Underlying price: 185.30
✓ Parsed 20 strikes
✓ Batch inserted 20 rows
✓ Stored data for NSE:ABCAPITAL-EQ (20 rows)
📈 NSE:ABCAPITAL-EQ: underlying=185.30, strikes=20
⏱ Waiting 3 seconds before next symbol...
```

---

## How the Login Flow Works

Your `login()` function automatically handles:

1. **Send OTP**: Requests one-time password to your Fyers account
2. **Verify TOTP**: Uses your TOTP key from `.env` to generate and verify the code
3. **Verify PIN**: Confirms your PIN for additional security
4. **Get Auth Code**: Obtains authorization code for token exchange
5. **Generate Token**: Creates access token for API calls
6. **Store Token**: Saves token in Supabase for reuse

All steps are logged for transparency.

---

## Troubleshooting

### ❌ "Missing Fyers credentials in .env"

**Solution**: You're missing required environment variables. Check:
```bash
# From project directory
cat .env
```

Make sure all these are present:
- FY_ID
- TOTP_KEY
- PIN
- CLIENT_ID
- SECRET_KEY

---

### ❌ "OTP send failed"

**Possible causes:**
- Invalid FY_ID
- Fyers API server down
- Network connection issue

**Solution:**
- Verify FY_ID format (e.g., `XY1234`)
- Check internet connection
- Wait and retry

---

### ❌ "TOTP verification failed"

**Possible causes:**
- Wrong TOTP_KEY
- System clock out of sync
- TOTP code expired (usually 30 seconds)

**Solution:**
- Verify TOTP_KEY is correct (copy from Fyers settings)
- Sync system clock: `ntpdate -s time.nist.gov` (Linux/Mac)
- Retry (TOTP codes change every 30 seconds)

---

### ❌ "PIN verification failed"

**Possible causes:**
- Wrong PIN
- Wrong format

**Solution:**
- Verify PIN is correct
- PIN should be 4-6 digits
- No spaces or special characters

---

### ❌ "Database connection failed"

**Possible causes:**
- Wrong Supabase credentials
- Network blocked
- Supabase server down

**Solution:**
- Verify SUPABASE_HOST, USER, PASSWORD
- Test connection manually:
  ```bash
  psql -h your-project.supabase.co -U postgres -d postgres
  ```

---

### ✅ "Everything looks good but data not being stored"

**Check:**
1. Is the pipeline running? (Should show "Fetching..." messages)
2. Is database connection stable?
3. Check logs:
   ```bash
   tail -f option_chain.log
   ```
4. Query database:
   ```sql
   SELECT COUNT(*) FROM option_chain_data;
   SELECT * FROM option_chain_data LIMIT 5;
   ```

---

## Security Notes

⚠️ **IMPORTANT**: Never share your `.env` file!

Your `.env` contains:
- TOTP key (authentication secret)
- PIN (login credential)
- Fyers credentials
- Database password

### Best Practices

1. **Add to .gitignore** (already done):
   ```
   .env
   .env.local
   *.log
   ```

2. **On Servers**:
   - Use environment variables, not files
   - Rotate credentials regularly
   - Use secret management (AWS Secrets Manager, etc.)

3. **Permissions**:
   ```bash
   # Make .env readable only by you
   chmod 600 .env
   ```

4. **Backup**:
   - Store credentials securely
   - Use password manager
   - Never commit to git

---

## Performance Tips

1. **Increase TOTP Buffer**: If you get "TOTP failed" errors, Fyers adds a 5-second delay. This is normal.

2. **Add More Symbols**: Edit SYMBOLS list to track more stocks:
   ```python
   SYMBOLS = [
       "NSE:SBIN-EQ",
       "NSE:ABCAPITAL-EQ",
       "NSE:TCS-EQ",
       "NSE:INFY-EQ",
       "NSE:LT-EQ",
   ]
   ```

3. **Monitor Performance**:
   ```bash
   # Watch logs in real-time
   tail -f option_chain.log
   
   # Check database size
   psql -c "SELECT COUNT(*) FROM option_chain_data;"
   
   # Check token status
   psql -c "SELECT * FROM fyers_tokens;"
   ```

---

## Next Steps

1. ✅ Fill in `.env` with your credentials
2. ✅ Run `python test_setup.py` to validate
3. ✅ Run `python integration_example.py` to start pipeline
4. ✅ Monitor logs: `tail -f option_chain.log`
5. ✅ Query data from Supabase
6. ✅ Build analytics/alerts on top

---

## Support Resources

- **Fyers Documentation**: https://api.fyers.in/docs
- **Supabase Docs**: https://supabase.com/docs
- **Option Chain Data**: Check logs for structure

---

**Version**: 1.0.0 | **Updated**: April 28, 2026
