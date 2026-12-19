import os
import tempfile

# Configure a throwaway database and simulation mode BEFORE the app is imported.
_tmp = tempfile.mkdtemp()
os.environ["DAUYS_DB"] = os.path.join(_tmp, "test.sqlite")
os.environ["ADMIN_TOKEN"] = "test-admin"
os.environ["CIPHERPAY_API_KEY"] = ""
os.environ["CIPHERPAY_WEBHOOK_SECRET"] = "whsec_test"
os.environ["POLL_INTERVAL_S"] = "3600"
