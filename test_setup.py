"""
Test & Validation Script
Verify all components are working before running the main pipeline
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment
load_dotenv()


def test_environment():
    """Test environment variables."""
    logger.info("\n🔍 Testing Environment Variables...")
    
    required_vars = [
        'SUPABASE_HOST',
        'SUPABASE_DB',
        'SUPABASE_USER',
        'SUPABASE_PASSWORD',
        'SUPABASE_PORT'
    ]
    
    missing = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            logger.info(f"✓ {var}: {value if var != 'SUPABASE_PASSWORD' else '*' * len(value)}")
        else:
            logger.warning(f"✗ {var}: NOT SET")
            missing.append(var)
    
    if missing:
        logger.error(f"❌ Missing variables: {', '.join(missing)}")
        logger.info("Run: cp .env.example .env")
        logger.info("Edit .env with your Supabase credentials")
        return False
    
    logger.info("✓ All environment variables set")
    return True


def test_database_connection():
    """Test Supabase/PostgreSQL connection."""
    logger.info("\n🔍 Testing Database Connection...")
    
    try:
        import psycopg2
        
        host = os.getenv('SUPABASE_HOST')
        database = os.getenv('SUPABASE_DB')
        user = os.getenv('SUPABASE_USER')
        password = os.getenv('SUPABASE_PASSWORD')
        port = os.getenv('SUPABASE_PORT', 5432)
        
        logger.info(f"  Connecting to {user}@{host}:{port}/{database}...")
        
        conn = psycopg2.connect(
            host=host,
            database=database,
            user=user,
            password=password,
            port=port
        )
        
        logger.info("✓ Database connection successful")
        
        # Check tables
        cur = conn.cursor()
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'fyers_tokens'
            );
        """)
        
        tokens_exists = cur.fetchone()[0]
        if tokens_exists:
            logger.info("✓ fyers_tokens table exists")
        else:
            logger.warning("⚠ fyers_tokens table does not exist (will be auto-created)")
        
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'option_chain_data'
            );
        """)
        
        data_exists = cur.fetchone()[0]
        if data_exists:
            logger.info("✓ option_chain_data table exists")
        else:
            logger.warning("⚠ option_chain_data table does not exist (will be auto-created)")
        
        cur.close()
        conn.close()
        
        return True
    
    except ImportError:
        logger.error("✗ psycopg2 not installed")
        logger.info("Run: pip install -r requirements.txt")
        return False
    
    except Exception as e:
        logger.error(f"✗ Database connection failed: {e}")
        logger.info("Verify Supabase credentials in .env")
        return False


def test_dependencies():
    """Test all required Python packages."""
    logger.info("\n🔍 Testing Dependencies...")
    
    required_packages = [
        'pandas',
        'psycopg2',
        'dotenv'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            logger.info(f"✓ {package}")
        except ImportError:
            logger.warning(f"✗ {package}: NOT INSTALLED")
            missing.append(package)
    
    if missing:
        logger.error(f"❌ Missing packages: {', '.join(missing)}")
        logger.info("Run: pip install -r requirements.txt")
        return False
    
    logger.info("✓ All dependencies installed")
    return True


def test_main_module():
    """Test main.py imports correctly."""
    logger.info("\n🔍 Testing Main Module...")
    
    try:
        from main import (
            DatabaseManager,
            TokenManager,
            OptionChainFetcher,
            DataStorage,
            OptionChainPipeline
        )
        
        logger.info("✓ DatabaseManager")
        logger.info("✓ TokenManager")
        logger.info("✓ OptionChainFetcher")
        logger.info("✓ DataStorage")
        logger.info("✓ OptionChainPipeline")
        
        logger.info("✓ All modules imported successfully")
        return True
    
    except ImportError as e:
        logger.error(f"✗ Module import failed: {e}")
        return False


def test_integration_module():
    """Test integration_example.py imports correctly."""
    logger.info("\n🔍 Testing Integration Module...")
    
    try:
        import integration_example
        logger.info("✓ integration_example.py imports successfully")
        return True
    
    except ImportError as e:
        logger.error(f"⚠ integration_example.py import failed: {e}")
        logger.info("This is OK if you haven't integrated with Fyers yet")
        return True  # Not critical
    except Exception as e:
        logger.error(f"⚠ integration_example.py error: {e}")
        logger.info("This is OK if you haven't set up Fyers credentials")
        return True  # Not critical


def test_file_structure():
    """Test all required files exist."""
    logger.info("\n🔍 Testing File Structure...")
    
    required_files = [
        'main.py',
        'integration_example.py',
        'requirements.txt',
        '.env.example',
        'README.md'
    ]
    
    missing = []
    for filename in required_files:
        if os.path.exists(filename):
            logger.info(f"✓ {filename}")
        else:
            logger.warning(f"✗ {filename}: MISSING")
            missing.append(filename)
    
    if missing:
        logger.error(f"❌ Missing files: {', '.join(missing)}")
        return False
    
    logger.info("✓ All required files present")
    return True


def print_summary(results):
    """Print test summary."""
    logger.info("\n" + "="*60)
    logger.info("TEST SUMMARY")
    logger.info("="*60)
    
    for name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{status} - {name}")
    
    total = len(results)
    passed = sum(results.values())
    
    logger.info("="*60)
    logger.info(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("\n🎉 All tests passed! Ready to run pipeline.")
        logger.info("\nNext steps:")
        logger.info("1. Edit integration_example.py with your login() function")
        logger.info("2. Edit integration_example.py with your SYMBOLS list")
        logger.info("3. Run: python integration_example.py")
        return True
    else:
        logger.error("\n⚠️ Some tests failed. Please fix issues above.")
        return False


def main():
    """Run all tests."""
    logger.info("🧪 FYERS OPTION CHAIN PIPELINE - TEST SUITE")
    logger.info("="*60)
    
    results = {
        "File Structure": test_file_structure(),
        "Environment Variables": test_environment(),
        "Dependencies": test_dependencies(),
        "Main Module": test_main_module(),
        "Integration Module": test_integration_module(),
        "Database Connection": test_database_connection(),
    }
    
    success = print_summary(results)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
