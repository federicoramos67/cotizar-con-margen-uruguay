"""ARCE OCDS: extract awarded lines and pre-bid snapshots for one catalog code."""

import sys
import json
import re
import zipfile
import pandas as pd

CODE = "33672"


def extract(archives):
    award = []
    tend = []
    for f in archives:
        with zipfile.ZipFile(f) as z:
            for n in sorted(z.namelist()):
                m = re.fullmatch(r"([al])-\d\d-\d{4}\.json", n.split("/")[-1])
                if not m:
                    continue
                for r in json.loads(z.read(n))["releases"]:
                    t = r.get("tender", {})
                    close = t.get("tenderPeriod", {}).get("endDate")
                    if close:
                        for i in t.get("items", []):
                            if str(i.get("classification", {}).get("id")) != CODE:
                                continue
                            tend.append(
                                (
                                    r["ocid"],
                                    str(i["id"]),
                                    r["date"],
                                    close,
                                    t.get("procurementMethodDetails"),
                                    t.get("procurementMethod"),
                                    i.get("quantity"),
                                )
                            )
                    for a in r.get("awards", []):
                        if a.get("status") != "active":
                            continue
                        for i in a.get("items", []):
                            u = i.get("unit", {})
                            v = u.get("value", {})
                            if (
                                str(i.get("classification", {}).get("id")) != CODE
                                or v.get("currency") != "UYU"
                                or not (v.get("amount") or 0) > 0
                                or not (i.get("quantity") or 0) > 0
                            ):
                                continue
                            award.append(
                                (
                                    r["ocid"],
                                    str(i["id"]),
                                    r["date"],
                                    str(a["id"]),
                                    i["quantity"],
                                    v["amount"],
                                    u.get("name", ""),
                                )
                            )
    return (
        pd.DataFrame(
            award,
            columns="ocid item published award_id awarded_quantity actual unit".split(),
        ).drop_duplicates(),
        pd.DataFrame(
            tend,
            columns="ocid item snapshot deadline method competition offered_qty".split(),
        ).drop_duplicates(),
    )


if __name__ == "__main__":
    a, t = extract(sys.argv[1:])
    print(a.shape, t.shape, a.ocid.nunique())
    print(a.unit.value_counts())
    print(t.method.value_counts())
    a.to_csv("raw_awards.csv", index=False)
    t.to_csv("raw_tenders.csv", index=False)
