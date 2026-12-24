import os
import tempfile

os.environ.update(
    APP_SECRET="test", EVAL_HOOKS="1", OPS_TOKEN="ops", TMS_KEY="k",
    DATABASE_URL=f"sqlite:///{tempfile.mkdtemp()}/test.db")
