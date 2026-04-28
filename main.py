"""
Fyers Option Chain Data Pipeline
Production-ready script for token management, option chain fetching, and Supabase storage.
"""

import os
import sys
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json

import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# =========================================================
# LOGGING SETUP
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('option_chain.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# =========================================================
# DATABASE CONNECTION SETUP
# =========================================================

class DatabaseManager:
    """Manages Supabase/PostgreSQL connections and operations."""
    
    def __init__(self):
        self.conn = None
        self.host = os.getenv('SUPABASE_HOST')
        self.database = os.getenv('SUPABASE_DB')
        self.user = os.getenv('SUPABASE_USER')
        self.password = os.getenv('SUPABASE_PASSWORD')
        self.port = os.getenv('SUPABASE_PORT', 5432)
        
        if not all([self.host, self.database, self.user, self.password]):
            raise ValueError("Missing Supabase credentials in environment variables")
    
    def connect(self):
        """Establish database connection."""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port=self.port
            )
            logger.info("✓ Connected to Supabase")
        except psycopg2.Error as e:
            logger.error(f"✗ Database connection failed: {e}")
            raise
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("✓ Database connection closed")
    
    def execute_query(self, query: str, params: tuple = None) -> Optional[list]:
        """Execute a SELECT query and return results."""
        try:
            cur = self.conn.cursor()
            cur.execute(query, params or ())
            result = cur.fetchall()
            cur.close()
            return result
        except psycopg2.Error as e:
            logger.error(f"✗ Query execution failed: {e}")
            self.conn.rollback()
            return None
    
    def execute_update(self, query: str, params: tuple = None) -> bool:
        """Execute INSERT/UPDATE/DELETE query."""
        try:
            cur = self.conn.cursor()
            cur.execute(query, params or ())
            self.conn.commit()
            cur.close()
            return True
        except psycopg2.Error as e:
            logger.error(f"✗ Update failed: {e}")
            self.conn.rollback()
            return False
    
    def batch_insert(self, query: str, data: List[tuple]) -> bool:
        """Execute batch insert using executemany."""
        try:
            cur = self.conn.cursor()
            execute_batch(cur, query, data, page_size=1000)
            self.conn.commit()
            logger.info(f"✓ Batch inserted {len(data)} rows")
            cur.close()
            return True
        except psycopg2.Error as e:
            logger.error(f"✗ Batch insert failed: {e}")
            self.conn.rollback()
            return False
    
    def create_tables(self):
        """Create required tables if they don't exist."""
        try:
            cur = self.conn.cursor()
            
            # Create fyers_tokens table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS fyers_tokens (
                    id SERIAL PRIMARY KEY,
                    access_token TEXT NOT NULL,
                    refresh_token TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    UNIQUE(id)
                );
            """)
            
            # Create option_chain_data table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS option_chain_data (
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
            """)
            
            # Create indexes for faster queries
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_option_chain_symbol 
                ON option_chain_data(symbol);
            """)
            
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_option_chain_timestamp 
                ON option_chain_data(timestamp);
            """)
            
            self.conn.commit()
            logger.info("✓ Tables created/verified")
            cur.close()
        except psycopg2.Error as e:
            logger.error(f"✗ Table creation failed: {e}")
            self.conn.rollback()


# =========================================================
# TOKEN MANAGEMENT
# =========================================================

class TokenManager:
    """Manages Fyers access tokens with auto-refresh logic."""
    
    def __init__(self, db: DatabaseManager, login_func):
        self.db = db
        self.login_func = login_func
        self.token_expiry_buffer = 300  # 5 minutes before expiry
    
    def store_token(self, access_token: str, refresh_token: str) -> bool:
        """Store token in database with expiry time."""
        expires_at = datetime.now() + timedelta(hours=6)
        
        query = """
            DELETE FROM fyers_tokens WHERE id = 1;
            INSERT INTO fyers_tokens (id, access_token, refresh_token, expires_at)
            VALUES (%s, %s, %s, %s);
        """
        
        try:
            cur = self.db.conn.cursor()
            cur.execute("DELETE FROM fyers_tokens WHERE id = 1;")
            cur.execute(
                "INSERT INTO fyers_tokens (id, access_token, refresh_token, expires_at) VALUES (%s, %s, %s, %s);",
                (1, access_token, refresh_token, expires_at)
            )
            self.db.conn.commit()
            cur.close()
            logger.info("✓ Token stored successfully (expires at %s)", expires_at)
            return True
        except psycopg2.Error as e:
            logger.error(f"✗ Token storage failed: {e}")
            self.db.conn.rollback()
            return False
    
    def get_valid_token(self) -> Optional[str]:
        """Get valid access token, refresh if needed."""
        try:
            query = "SELECT access_token, refresh_token, expires_at FROM fyers_tokens WHERE id = 1;"
            result = self.db.execute_query(query)
            
            if not result:
                logger.info("⚡ No token found. Calling login()...")
                return self._login_and_store()
            
            access_token, refresh_token, expires_at = result[0]
            now = datetime.now()
            
            # Check if token is expired or about to expire
            if expires_at < (now + timedelta(seconds=self.token_expiry_buffer)):
                logger.info("⚡ Token expired/expiring. Refreshing...")
                return self._login_and_store()
            
            logger.info("✓ Token reused (valid until %s)", expires_at)
            return access_token
        
        except Exception as e:
            logger.error(f"✗ Token retrieval failed: {e}")
            return None
    
    def _login_and_store(self) -> Optional[str]:
        """Call login function and store token."""
        try:
            response = self.login_func()
            
            if not response or 'access_token' not in response:
                logger.error("✗ Login failed or invalid response")
                return None
            
            access_token = response.get('access_token')
            refresh_token = response.get('refresh_token', '')
            
            if self.store_token(access_token, refresh_token):
                logger.info("✓ New token obtained and stored")
                return access_token
            
            return None
        
        except Exception as e:
            logger.error(f"✗ Login and store failed: {e}")
            return None


# =========================================================
# OPTION CHAIN FETCHING & PARSING
# =========================================================

class OptionChainFetcher:
    """Fetches and parses option chain data from Fyers API."""
    
    MAX_RETRIES = 3
    RETRY_DELAY = 2
    
    def __init__(self, fyers_client):
        self.fyers = fyers_client
    
    def fetch_option_chain(self, symbol: str) -> Optional[Dict]:
        """Fetch option chain with retry logic."""
        for attempt in range(self.MAX_RETRIES):
            try:
                logger.info(f"📊 Fetching {symbol} (attempt {attempt + 1}/{self.MAX_RETRIES})")
                
                response = self.fyers.optionchain({
                    "symbol": symbol,
                    "strikecount": 10,
                    "timestamp": ""
                })
                
                if response and 'data' in response:
                    logger.info(f"✓ {symbol} fetched successfully")
                    return response
                
                logger.warning(f"⚠ Invalid response for {symbol}")
            
            except Exception as e:
                logger.error(f"✗ Fetch failed for {symbol} (attempt {attempt + 1}): {e}")
            
            if attempt < self.MAX_RETRIES - 1:
                time.sleep(self.RETRY_DELAY)
        
        logger.error(f"✗ Failed to fetch {symbol} after {self.MAX_RETRIES} retries")
        return None
    
    def parse_option_chain(self, response: Dict) -> Tuple[pd.DataFrame, float]:
        """Parse option chain response into structured format."""
        try:
            options_chain = response.get('data', {}).get('optionsChain', [])
            
            if not options_chain:
                logger.warning("⚠ Empty option chain data")
                return pd.DataFrame(), 0.0
            
            ce_data = {}
            pe_data = {}
            underlying_price = 0.0
            
            # First pass: collect data by strike and identify underlying
            for row in options_chain:
                option_type = row.get('option_type', '')
                strike_price = row.get('strike_price', -1)
                ltp = row.get('ltp', 0)
                
                # Underlying row
                if option_type == '' and strike_price == -1:
                    underlying_price = ltp
                    logger.info(f"  Underlying price: {underlying_price}")
                
                # CE rows
                elif option_type == 'CE' and strike_price != -1:
                    ce_data[strike_price] = row
                
                # PE rows
                elif option_type == 'PE' and strike_price != -1:
                    pe_data[strike_price] = row
            
            # Merge CE and PE data
            merged_data = []
            all_strikes = set(ce_data.keys()) | set(pe_data.keys())
            
            for strike in sorted(all_strikes):
                ce_row = ce_data.get(strike, {})
                pe_row = pe_data.get(strike, {})
                
                merged_data.append({
                    'strike_price': strike,
                    'call_oi': ce_row.get('oi', 0),
                    'put_oi': pe_row.get('oi', 0),
                    'call_change_oi': ce_row.get('oich', 0),
                    'put_change_oi': pe_row.get('oich', 0),
                    'call_volume': ce_row.get('volume', 0),
                    'put_volume': pe_row.get('volume', 0),
                    'call_ltp': ce_row.get('ltp', 0),
                    'put_ltp': pe_row.get('ltp', 0),
                    'underlying_price': underlying_price,
                    'timestamp': datetime.now()
                })
            
            df = pd.DataFrame(merged_data)
            logger.info(f"✓ Parsed {len(df)} strikes")
            return df, underlying_price
        
        except Exception as e:
            logger.error(f"✗ Parsing failed: {e}")
            return pd.DataFrame(), 0.0


# =========================================================
# DATABASE STORAGE
# =========================================================

class DataStorage:
    """Handles saving option chain data to database."""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def save_option_chain(self, symbol: str, df: pd.DataFrame) -> bool:
        """Save option chain data to database."""
        if df.empty:
            logger.warning(f"⚠ No data to save for {symbol}")
            return False
        
        try:
            # Prepare data for batch insert
            data = []
            for _, row in df.iterrows():
                data.append((
                    symbol,
                    float(row['strike_price']),
                    float(row['call_oi']),
                    float(row['put_oi']),
                    float(row['call_change_oi']),
                    float(row['put_change_oi']),
                    float(row['call_volume']),
                    float(row['put_volume']),
                    float(row['call_ltp']),
                    float(row['put_ltp']),
                    float(row['underlying_price']),
                    row['timestamp']
                ))
            
            query = """
                INSERT INTO option_chain_data 
                (symbol, strike_price, call_oi, put_oi, call_change_oi, put_change_oi,
                 call_volume, put_volume, call_ltp, put_ltp, underlying_price, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (symbol, strike_price, timestamp) DO UPDATE SET
                    call_oi = EXCLUDED.call_oi,
                    put_oi = EXCLUDED.put_oi,
                    call_change_oi = EXCLUDED.call_change_oi,
                    put_change_oi = EXCLUDED.put_change_oi,
                    call_volume = EXCLUDED.call_volume,
                    put_volume = EXCLUDED.put_volume,
                    call_ltp = EXCLUDED.call_ltp,
                    put_ltp = EXCLUDED.put_ltp,
                    underlying_price = EXCLUDED.underlying_price;
            """
            
            if self.db.batch_insert(query, data):
                logger.info(f"✓ Stored data for {symbol} ({len(data)} rows)")
                return True
            
            return False
        
        except Exception as e:
            logger.error(f"✗ Storage failed for {symbol}: {e}")
            return False


# =========================================================
# MAIN LOOP
# =========================================================

class OptionChainPipeline:
    """Main orchestrator for the option chain data pipeline."""
    
    def __init__(self, symbols: List[str], login_func, fyers_client_factory):
        self.symbols = symbols
        self.login_func = login_func
        self.fyers_client_factory = fyers_client_factory
        self.db = None
        self.token_mgr = None
        self.fetcher = None
        self.storage = None
    
    def initialize(self):
        """Initialize all components."""
        try:
            self.db = DatabaseManager()
            self.db.connect()
            self.db.create_tables()
            
            self.token_mgr = TokenManager(self.db, self.login_func)
            self.fetcher = OptionChainFetcher(None)  # Will be initialized per loop
            self.storage = DataStorage(self.db)
            
            logger.info("✓ Pipeline initialized successfully")
        except Exception as e:
            logger.error(f"✗ Pipeline initialization failed: {e}")
            raise
    
    def shutdown(self):
        """Gracefully shutdown pipeline."""
        try:
            if self.db:
                self.db.close()
            logger.info("✓ Pipeline shutdown complete")
        except Exception as e:
            logger.error(f"✗ Shutdown error: {e}")
    
    def run(self):
        """Run continuous data collection loop."""
        logger.info(f"🚀 Starting pipeline for symbols: {self.symbols}")
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                for symbol in self.symbols:
                    try:
                        # Get valid token
                        access_token = self.token_mgr.get_valid_token()
                        if not access_token:
                            logger.error(f"✗ Could not obtain token for {symbol}")
                            time.sleep(3)
                            continue
                        
                        # Initialize Fyers client with token
                        fyers = self.fyers_client_factory(access_token)
                        self.fetcher.fyers = fyers
                        
                        # Fetch option chain
                        response = self.fetcher.fetch_option_chain(symbol)
                        if not response:
                            time.sleep(3)
                            continue
                        
                        # Parse data
                        df, underlying_price = self.fetcher.parse_option_chain(response)
                        if df.empty:
                            time.sleep(3)
                            continue
                        
                        # Add symbol to dataframe
                        df['symbol'] = symbol
                        
                        # Save to database
                        self.storage.save_option_chain(symbol, df)
                        
                        logger.info(f"📈 {symbol}: underlying={underlying_price}, strikes={len(df)}")
                    
                    except Exception as e:
                        logger.error(f"✗ Error processing {symbol}: {e}")
                    
                    finally:
                        # Delay between symbols
                        logger.info("⏱ Waiting 3 seconds before next symbol...")
                        time.sleep(3)
        
        except KeyboardInterrupt:
            logger.info("\n⏹ Stopping pipeline...")
        except Exception as e:
            logger.error(f"✗ Fatal error in main loop: {e}")
        finally:
            self.shutdown()


# =========================================================
# MAIN ENTRY POINT
# =========================================================

if __name__ == "__main__":
    # =====================================================
    # CONFIGURATION
    # =====================================================
    
    SYMBOLS = ["NSE:SBIN-EQ", "NSE:ABCAPITAL-EQ"]
    
    # Import your login and Fyers client factory functions
    # from your fyers module
    try:
        from fyers_apiv3.FyersWebsocket import data_ws  # or your actual import
        from fyers_apiv3 import fyersModel  # or your actual import
        
        def login_func():
            """Your existing login function that returns token dict."""
            # Replace with your actual login implementation
            raise NotImplementedError("Implement your login() function")
        
        def fyers_client_factory(access_token: str):
            """Create Fyers client with access token."""
            # Replace with your actual client initialization
            raise NotImplementedError("Implement your fyers client factory")
        
    except ImportError as e:
        logger.error(f"✗ Failed to import Fyers modules: {e}")
        sys.exit(1)
    
    # =====================================================
    # RUN PIPELINE
    # =====================================================
    
    try:
        pipeline = OptionChainPipeline(SYMBOLS, login_func, fyers_client_factory)
        pipeline.initialize()
        pipeline.run()
    except Exception as e:
        logger.error(f"✗ Pipeline failed: {e}")
        sys.exit(1)
