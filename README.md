# Fyers Option Chain Data Pipeline

A production-ready Python system for collecting, parsing, and storing option chain data from Fyers API into Supabase.

## 📋 Features

✅ **Token Management**
- Automatic token storage in PostgreSQL/Supabase
- 6-hour token validity with auto-refresh
- UPSERT logic to maintain single active token

✅ **Option Chain Fetching**
- Support for multiple symbols
- Automatic retry logic (max 3 retries)
- Error handling and recovery

✅ **Data Parsing**
- Intelligent CE/PE data mapping
- Underlying price extraction
- Strike-wise consolidation

✅ **Database Operations**
- Batch insert for high-performance writing
- UNIQUE constraint on (symbol, strike_price, timestamp)
- Automatic table creation on startup

✅ **Continuous Loop**
- 3-second delays between symbol fetches
- Graceful error handling
- Comprehensive logging to file and console

✅ **Production-Ready**
- Modular, OOP design
- Exception handling throughout
- Comprehensive logging
- Database connection pooling

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                 TokenManager                             │
│  ┌──────────────────────────────────────────────────┐   │
│  │ • Store tokens in fyers_tokens table             │   │
│  │ • Fetch and validate token expiry                │   │
│  │ • Auto-refresh on demand                         │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│          OptionChainFetcher                              │
│  ┌──────────────────────────────────────────────────┐   │
│  │ • Fetch data for each symbol                    │   │
│  │ • Retry logic (3 attempts)                       │   │
│  │ • Parse CE/PE data                               │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│            DataStorage                                   │
│  ┌──────────────────────────────────────────────────┐   │
│  │ • Batch insert into option_chain_data table     │   │
│  │ • Handle conflicts via ON CONFLICT               │   │
│  │ • Logging and error handling                     │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│         OptionChainPipeline (Main Loop)                  │
│  ┌──────────────────────────────────────────────────┐   │
│  │ • Orchestrates all components                   │   │
│  │ • Runs continuous loop with 3s delays           │   │
│  │ • Handles graceful shutdown                     │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

---

## 📦 Database Schema

### `fyers_tokens` Table
```sql
CREATE TABLE fyers_tokens (
    id SERIAL PRIMARY KEY,
    access_token TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    UNIQUE(id)
);
```

**Notes:**
- Only 1 row (id=1) is maintained at any time
- `expires_at` is set to current_time + 6 hours on token storage
- Auto-delete old row + insert new (UPSERT pattern)

### `option_chain_data` Table
```sql
CREATE TABLE option_chain_data (
    id SERIAL PRIMARY KEY,
    symbol TEXT NOT NULL,
    strike_price FLOAT NOT NULL,
    call_oi FLOAT,
    put_oi FLOAT,
    call_change_oi FLOAT,
    put_change_oi FLOAT,
    call_volume FLOAT,
    put_volume FLOAT,
    call_ltp FLOAT,
    put_ltp FLOAT,
    underlying_price FLOAT,
    timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, strike_price, timestamp)
);
```

**Indexes:**
- `idx_option_chain_symbol` on symbol
- `idx_option_chain_timestamp` on timestamp

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your Supabase credentials:

```env
SUPABASE_HOST=your-project.supabase.co
SUPABASE_DB=postgres
SUPABASE_USER=postgres
SUPABASE_PASSWORD=your_password
SUPABASE_PORT=5432

FYERS_APP_ID=your_app_id
FYERS_APP_SECRET=your_app_secret
FYERS_PIN=your_pin
```

### 3. Prepare Your Login Function

Edit `integration_example.py` and update the `login()` function with your working login implementation:

```python
def login():
    # Your existing login code that returns:
    # {"access_token": "...", "refresh_token": "..."}
    pass
```

### 4. Run Pipeline

```bash
python integration_example.py
```

Expected output:
```
2024-04-28 10:15:30 - __main__ - INFO - 🚀 Starting pipeline for symbols: ['NSE:SBIN-EQ', 'NSE:ABCAPITAL-EQ']
2024-04-28 10:15:30 - __main__ - INFO - ✓ Connected to Supabase
2024-04-28 10:15:30 - __main__ - INFO - ✓ Tables created/verified
2024-04-28 10:15:30 - __main__ - INFO - ⚡ No token found. Calling login()...
2024-04-28 10:15:35 - __main__ - INFO - ✓ New token obtained and stored
2024-04-28 10:15:35 - __main__ - INFO - 📊 Fetching NSE:SBIN-EQ (attempt 1/3)
2024-04-28 10:15:37 - __main__ - INFO - ✓ NSE:SBIN-EQ fetched successfully
2024-04-28 10:15:37 - __main__ - INFO - ✓ Parsed 20 strikes
2024-04-28 10:15:37 - __main__ - INFO - ✓ Stored data for NSE:SBIN-EQ (20 rows)
2024-04-28 10:15:37 - __main__ - INFO - ⏱ Waiting 3 seconds before next symbol...
```

---

## 🔧 File Structure

```
fyers_28-04-2026/
├── main.py                      # Core pipeline implementation
├── integration_example.py       # Integration guide with your code
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
├── .env                         # Your actual credentials (not in git)
├── option_chain.log             # Log file (auto-created)
├── README.md                    # This file
└── logs/                        # Fyers client logs (auto-created)
```

---

## 📊 Data Flow

```
Loop Iteration:
┌─────────────────────────────────────────────────────────┐
│                                                           │
│  For each symbol in SYMBOLS:                            │
│  ├─ get_valid_token() → Returns access_token            │
│  ├─ Initialize Fyers client with token                  │
│  ├─ fetch_option_chain(symbol) → API Response          │
│  ├─ parse_option_chain(response) → DataFrame            │
│  ├─ save_option_chain(symbol, df) → Insert to DB       │
│  └─ sleep(3 seconds)                                    │
│                                                           │
│  Repeat loop...                                          │
└─────────────────────────────────────────────────────────┘
```

**Example Timeline:**
```
T+0s:  Start loop
T+1s:  NSE:SBIN-EQ fetched
T+2s:  NSE:SBIN-EQ stored
T+2s:  Sleep 3s
T+5s:  NSE:ABCAPITAL-EQ fetched
T+6s:  NSE:ABCAPITAL-EQ stored
T+6s:  Sleep 3s
T+9s:  Repeat from T+0s
```

---

## 🔐 Token Management Logic

```
Token Request:
├─ Query DB for existing token
├─ If exists:
│  ├─ Check expiry (current_time + 5min buffer)
│  ├─ If valid → Return token ✓
│  └─ If expired → Call login() → Store new token → Return ✓
└─ If not exists:
   └─ Call login() → Store token → Return ✓

Storage:
├─ Delete existing row (id=1)
└─ Insert new token with expires_at = now + 6 hours
```

---

## 📈 Example Data Structure

### Input API Response
```json
{
  "data": {
    "optionsChain": [
      {
        "option_type": "",
        "strike_price": -1,
        "ltp": 520.5        ← Underlying price
      },
      {
        "option_type": "CE",
        "strike_price": 500.0,
        "ltp": 25.50,
        "oi": 2500000,
        "oich": 100000,
        "volume": 50000
      },
      {
        "option_type": "PE",
        "strike_price": 500.0,
        "ltp": 5.20,
        "oi": 3200000,
        "oich": -50000,
        "volume": 45000
      },
      ...
    ]
  }
}
```

### Parsed DataFrame
```
   strike_price  call_oi  put_oi  call_change_oi  put_change_oi  call_volume  put_volume  call_ltp  put_ltp  underlying_price           timestamp
0          500.0  2500000 3200000      100000    -50000         50000       45000       25.50    5.20    520.5   2024-04-28 10:15:37.123456
1          510.0  2100000 3400000      80000     -40000         45000       50000       15.30    10.40   520.5   2024-04-28 10:15:37.123456
...
```

### Stored in DB
```sql
SELECT * FROM option_chain_data 
WHERE symbol = 'NSE:SBIN-EQ' 
ORDER BY strike_price LIMIT 3;

 id │ symbol │ strike_price │ call_oi │ put_oi │ call_change_oi │ put_change_oi │ call_volume │ put_volume │ call_ltp │ put_ltp │ underlying_price │          timestamp           │ created_at
────┼────────┼──────────────┼─────────┼────────┼────────────────┼───────────────┼─────────────┼────────────┼──────────┼─────────┼──────────────────┼──────────────────────────────┼──────────────────────────────
 1  │ NSE:SBIN-EQ │ 500     │ 2500000│ 3200000│ 100000     │ -50000        │ 50000       │ 45000      │ 25.50    │ 5.20    │ 520.5            │ 2024-04-28 10:15:37.123456  │ 2024-04-28 10:15:37.654321
 2  │ NSE:SBIN-EQ │ 510     │ 2100000│ 3400000│ 80000      │ -40000        │ 45000       │ 50000      │ 15.30    │ 10.40   │ 520.5            │ 2024-04-28 10:15:37.123456  │ 2024-04-28 10:15:37.654322
```

---

## ⚙️ Configuration & Tuning

### Token Expiry Buffer
In `TokenManager.__init__()`:
```python
self.token_expiry_buffer = 300  # Refresh 5 minutes before expiry
```

### Retry Configuration
In `OptionChainFetcher`:
```python
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds between retries
```

### Batch Insert Page Size
In `DatabaseManager.batch_insert()`:
```python
execute_batch(cur, query, data, page_size=1000)
```

### Loop Delay
In `main_loop()`:
```python
time.sleep(3)  # Seconds between symbols
```

### Symbols List
In `integration_example.py`:
```python
SYMBOLS = [
    "NSE:SBIN-EQ",
    "NSE:ABCAPITAL-EQ",
    # Add more...
]
```

---

## 📝 Logging

Logs are written to both console and file:

**Console:** Real-time monitoring
```
INFO - ✓ Token reused
INFO - 📊 Fetching NSE:SBIN-EQ
INFO - ✓ Parsed 20 strikes
INFO - ✓ Stored data for NSE:SBIN-EQ
```

**File:** `option_chain.log`
```bash
tail -f option_chain.log
```

Log levels:
- ✓ SUCCESS: INFO level
- ⚠ WARNING: WARNING level
- ✗ ERROR: ERROR level

---

## 🐛 Troubleshooting

### Token Not Persisting
- **Check:** Supabase connection string in `.env`
- **Verify:** `fyers_tokens` table exists (auto-created)
- **Test:** `SELECT * FROM fyers_tokens;`

### Option Chain API Failures
- **Check:** API rate limits (Fyers typically: 1000/min)
- **Retry:** System auto-retries 3 times
- **Logs:** Check `option_chain.log` for details

### Database Insert Failures
- **Check:** Network connection to Supabase
- **Verify:** `option_chain_data` table schema
- **Check:** UNIQUE constraint not violated

### Process Exits Unexpectedly
- **Enable:** Debug logging in `.env`: `DEBUG=True`
- **Review:** Full traceback in `option_chain.log`
- **Restart:** `python integration_example.py`

---

## 🔒 Security Best Practices

1. **Never commit `.env`** - Add to `.gitignore`:
   ```
   .env
   .env.local
   *.log
   __pycache__/
   ```

2. **Use strong database passwords**

3. **Rotate tokens regularly**

4. **Monitor logs for unauthorized access**

5. **Use Supabase RLS (Row Level Security)** for additional protection

---

## 📊 Query Examples

### Get Latest Data for a Symbol
```sql
SELECT symbol, strike_price, call_oi, put_oi, underlying_price
FROM option_chain_data
WHERE symbol = 'NSE:SBIN-EQ'
ORDER BY timestamp DESC
LIMIT 10;
```

### Get OI Change
```sql
SELECT 
  strike_price,
  LEAD(call_oi) OVER (ORDER BY timestamp DESC) - call_oi AS call_oi_change,
  LEAD(put_oi) OVER (ORDER BY timestamp DESC) - put_oi AS put_oi_change,
  timestamp
FROM option_chain_data
WHERE symbol = 'NSE:SBIN-EQ'
ORDER BY timestamp DESC;
```

### Highest Volume Strikes
```sql
SELECT 
  strike_price,
  call_volume + put_volume AS total_volume,
  call_ltp,
  put_ltp
FROM option_chain_data
WHERE symbol = 'NSE:SBIN-EQ'
AND timestamp = (SELECT MAX(timestamp) FROM option_chain_data WHERE symbol = 'NSE:SBIN-EQ')
ORDER BY total_volume DESC
LIMIT 10;
```

---

## 🎯 Next Steps

1. **Test integration:** Run `integration_example.py` with test credentials
2. **Monitor performance:** Check logs and database insert rate
3. **Scale symbols:** Add more symbols to `SYMBOLS` list
4. **Optimize queries:** Build analytics on top of stored data
5. **Alert system:** Add notifications for key events (high OI, unusual moves, etc.)

---

## 📞 Support

For issues or questions:
1. Check logs: `tail -f option_chain.log`
2. Verify credentials in `.env`
3. Test database connection: `psql -h host -U user -d db`
4. Review Fyers API documentation

---

## 📄 License

Production-ready code. Use and modify as needed.

---

**Last Updated:** April 28, 2026
**Version:** 1.0.0
**Status:** Production Ready ✓
