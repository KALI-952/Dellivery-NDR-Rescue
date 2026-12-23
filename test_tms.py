import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from tms_client import TMSClient

load_dotenv()
tms = TMSClient(os.environ["TMS_KEY"])

ndr = next(tms.list_ndr())
day = datetime.now(timezone(timedelta(hours=5, minutes=30))
                   ).date() + timedelta(days=1)
if day.weekday() == 6:      # Sunday
    day += timedelta(days=1)
body = {"date": day.isoformat(), "slot": "morning", "note": "test"}

for i in range(2):
    print(tms.write(ndr["awb"], "reattempt", body, ref=ndr["ndr_id"]))

print(tms.get_shipment(ndr["awb"]))
