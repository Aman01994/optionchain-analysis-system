"""
Integration Example: Fyers Option Chain Pipeline with Login

This file demonstrates how to wire up the main pipeline with:
1. Your Fyers login function (with OTP, TOTP, PIN)
2. Fyers client factory
3. Custom symbols list
"""

import os
import sys
import logging
from dotenv import load_dotenv
from typing_extensions import Required
from datetime import datetime, timedelta, date
from time import sleep
from fyers_apiv3 import fyersModel
import pyotp
import requests
import json
from urllib.parse import parse_qs, urlparse
import warnings
import base64

# Suppress warnings
warnings.filterwarnings("ignore")

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# =========================================================
# STEP 1: LOAD FYERS CREDENTIALS FROM ENV
# =========================================================

FY_ID = os.getenv('FY_ID')
TOTP_KEY = os.getenv('TOTP_KEY')
PIN = os.getenv('PIN')
client_id = os.getenv('CLIENT_ID')
secret_key = os.getenv('SECRET_KEY')
redirect_uri = os.getenv('REDIRECT_URI', 'http://localhost/callback')

# Validate required credentials
if not all([FY_ID, TOTP_KEY, PIN, client_id, secret_key]):
    logger.error("❌ Missing Fyers credentials in .env")
    logger.info("Update .env with: FY_ID, TOTP_KEY, PIN, CLIENT_ID, SECRET_KEY, REDIRECT_URI")
    sys.exit(1)

# Import the pipeline from main.py
from main import OptionChainPipeline


# =========================================================
# STEP 2: YOUR FYERS LOGIN FUNCTION
# =========================================================

def getEncodedString(string):
    """Encode string to base64."""
    string = str(string)
    base64_bytes = base64.b64encode(string.encode('ascii'))
    return base64_bytes.decode('ascii')


def login():
    """
    Complete Fyers login flow with OTP, TOTP, and PIN verification.
    Returns: {"access_token": "...", "refresh_token": "..."}
    """
    try:
        logger.info("🔐 Starting Fyers login flow...")
        
        # Step 1: Send login OTP
        URL_SEND_LOGIN_OTP = 'https://api-t2.fyers.in/vagator/v2/send_login_otp_v2'
        logger.info("  Sending login OTP...")
        res = requests.post(
            url=URL_SEND_LOGIN_OTP,
            json={'fy_id': getEncodedString(FY_ID), 'app_id': "2"}
        ).json()
        
        if 'request_key' not in res:
            logger.error(f"❌ OTP send failed: {res}")
            return None
        
        logger.info(f"✓ OTP sent (request_key: {res['request_key'][:20]}...)")
        
        # Step 2: Verify TOTP
        if datetime.now().second % 30 > 27:
            sleep(5)
        
        URL_VERIFY_TOTP = 'https://api-t2.fyers.in/vagator/v2/verify_otp'
        logger.info("  Verifying TOTP...")
        res2 = requests.post(
            url=URL_VERIFY_TOTP,
            json={'request_key': res['request_key'], 'otp': pyotp.TOTP(TOTP_KEY).now()}
        ).json()
        
        if 'request_key' not in res2:
            logger.error(f"❌ TOTP verification failed: {res2}")
            return None
        
        logger.info(f"✓ TOTP verified (request_key: {res2['request_key'][:20]}...)")
        
        # Step 3: Verify PIN
        ses = requests.Session()
        URL_VERIFY_OTP2 = "https://api-t2.fyers.in/vagator/v2/verify_pin_v2"
        payload2 = {
            'request_key': res2['request_key'],
            'identity_type': 'pin',
            'identifier': getEncodedString(PIN)
        }
        logger.info("  Verifying PIN...")
        res3 = ses.post(url=URL_VERIFY_OTP2, json=payload2).json()
        
        if 'data' not in res3 or 'access_token' not in res3['data']:
            logger.error(f"❌ PIN verification failed: {res3}")
            return None
        
        logger.info("✓ PIN verified")
        
        # Step 4: Get authorization code
        ses.headers.update({
            'authorization': f"Bearer {res3['data']['access_token']}"
        })
        
        TOKENURL = "https://api-t1.fyers.in/api/v3/token"
        payload3 = {
            "fyers_id": FY_ID,
            "app_id": client_id[:-4],
            "redirect_uri": redirect_uri,
            "appType": "100",
            "code_challenge": "",
            "state": "None",
            "scope": "",
            "nonce": "",
            "response_type": "code",
            "create_cookie": True
        }
        logger.info("  Getting authorization code...")
        res4 = ses.post(url=TOKENURL, json=payload3).json()
        
        if 'Url' not in res4:
            logger.error(f"❌ Authorization URL fetch failed: {res4}")
            return None
        
        url = res4['Url']
        parsed = urlparse(url)
        auth_code = parse_qs(parsed.query)['auth_code'][0]
        logger.info(f"✓ Authorization code obtained")
        
        # Step 5: Generate access token
        grant_type = "authorization_code"
        response_type = "code"
        session = fyersModel.SessionModel(
            client_id=client_id,
            secret_key=secret_key,
            redirect_uri=redirect_uri,
            response_type=response_type,
            grant_type=grant_type
        )
        
        session.set_token(auth_code)
        response = session.generate_token()
        
        if 'access_token' not in response:
            logger.error(f"❌ Token generation failed: {response}")
            return None
        
        logger.info("✓ Access token generated successfully")
        
        # Return token dict for TokenManager
        return {
            "access_token": response['access_token'],
            "refresh_token": response.get('refresh_token', '')
        }
    
    except Exception as e:
        logger.error(f"❌ Login failed: {e}")
        import traceback
        traceback.print_exc()
        return None


# =========================================================
# STEP 3: IMPLEMENT FYERS CLIENT FACTORY
# =========================================================

def create_fyers_client(access_token: str):
    """
    Factory function to create Fyers client with access token.
    
    Args:
        access_token: Valid Fyers access token from login()
    
    Returns:
        Initialized Fyers client object
    """
    try:
        logger.info(f"  Initializing Fyers client...")
        
        # Initialize Fyers client with access token
        fyers = fyersModel.FyersModel(
            client_id=client_id,
            is_async=False,
            token=access_token,
            log_path=os.getcwd()
        )
        
        # Validate client
        profile = fyers.get_profile()
        if profile and 'profile' in str(profile):
            logger.info(f"✓ Fyers client initialized")
        
        return fyers
    
    except Exception as e:
        logger.error(f"❌ Failed to create Fyers client: {e}")
        raise


# =========================================================
# STEP 4: CONFIGURE SYMBOLS TO TRACK
# =========================================================

SYMBOLS = [
    "NSE:SBIN-EQ",
    "NSE:ABCAPITAL-EQ",
    "NSE:TCS-EQ",
    # "NSE:INFY-EQ",
    # "NSE:RELIANCE-EQ",
]


# =========================================================
# STEP 5: RUN PIPELINE
# =========================================================

if __name__ == "__main__":
    """
    Main entry point for the option chain data pipeline.
    
    Setup before running:
    1. Copy .env.example to .env and fill in your Fyers credentials
    2. Install dependencies: pip install -r requirements.txt
    3. Configure SYMBOLS list above
    4. Run: python integration_example.py
    
    Expected flow:
    - Login to Fyers (OTP → TOTP → PIN)
    - Get access token
    - Store token in Supabase
    - Start continuous loop fetching option chain data
    """
    
    try:
        logger.info("🚀 Starting Fyers Option Chain Pipeline")
        logger.info(f"  Symbols: {SYMBOLS}")
        logger.info(f"  Supabase: {os.getenv('SUPABASE_HOST')}")
        
        # Create pipeline with your functions
        pipeline = OptionChainPipeline(
            symbols=SYMBOLS,
            login_func=login,
            fyers_client_factory=create_fyers_client
        )
        
        # Initialize and run
        pipeline.initialize()
        logger.info("✓ Pipeline initialized")
        logger.info("Press Ctrl+C to stop\n")
        
        pipeline.run()
    
    except KeyboardInterrupt:
        logger.info("\n⏹ Pipeline stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
