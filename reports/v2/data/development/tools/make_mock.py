"""Build v2/data/products.json (V2-B Mock Data) from the V1 baseline records.

The five product identities, label dates, voltages and UL fields are copied unchanged from the
legacy file; 04160 stays exactly in the legacy 8-key format. All added values are fictitious and
labelled Demo / Mock / 示範 / 模擬. No real certifications, standards, regulatory marks,
company names, addresses or operating/safety instructions.
"""
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\lewis_ProJ\FIA01")
legacy = json.loads((ROOT / "v1/data/products.json").read_text(encoding="utf-8"))
by_sn = {r["product_sn"]: dict(r) for r in legacy}

LONG_TEXT = (
    "Demo long text (Mock Data) for layout testing only. This paragraph is not a disposal, recycling "
    "or handling instruction and does not describe any real product.\n"
    "示範長文字（模擬資料），僅用於測試版面換行與中英文混排，並非任何實際產品的廢棄、回收或處理說明。"
    "Demo sentence repeated to make the text longer: lorem ipsum style filler text without meaning, "
    "used to check wrapping on narrow phone screens and wide desktop screens. "
    "示範用的補充文字，用來確認長段落在手機與桌面版的顯示是否完整且沒有被截斷。"
)

mock = {
    "9875513-04158": {  # most fields filled
        "is_mock_data": True,
        "model": "MOCK-MODEL-A1",
        "part_number": "MOCK-PN-0001",
        "label_version": "1.0",
        "last_updated": "2026-11-30T10:00:00+08:00",
        "manufacturing_place": "Demo Place A (Mock)",
        "manufacturing_date": "2026-11-20",
        "manufacturer": "Demo Manufacturer Co. (Mock Data)",
        "rated_capacity": "2600",
        "rated_capacity_unit": "mAh",
        "mass": "45.50",
        "mass_unit": "g",
        "chemistry": "Demo Chemistry X (Mock)",
        "other_certifications": None,
        "safety_precautions": ["Demo text 1 (Mock, not an instruction)", "Demo text 2 (Mock, not an instruction)"],
        "extinguishing_agent": "Demo value (Mock, not guidance)",
        "hazardous_substances": ["Demo substance A (Mock)", "Demo substance B (Mock)"],
        "disposal_recycling": "Demo text only (Mock Data). This is not a disposal or recycling instruction.",
        "collection_symbols": ["DEMO-SYMBOL-A (Mock)"],
        "documents": ["Demo document title A (Mock, no file)", "Demo document title B (Mock, no file)"],
    },
    "9875513-04159": {  # partial data; every other new key omitted
        "is_mock_data": True,
        "model": "MOCK-MODEL-B2",
        "label_version": "1.1",
        "manufacturer": "Demo Manufacturer Co. (Mock Data)",
        "rated_capacity": "2.5",
        "rated_capacity_unit": "Ah",
    },
    "9875513-04160": None,  # legacy 8-key record, unchanged
    "9875513-04161": {  # explicit null, empty lists, valid zero
        "is_mock_data": True,
        "model": None,
        "part_number": None,
        "label_version": "0",
        "last_updated": None,
        "manufacturing_place": None,
        "manufacturing_date": None,
        "manufacturer": None,
        "rated_capacity": None,
        "rated_capacity_unit": None,
        "mass": None,
        "mass_unit": None,
        "chemistry": None,
        "other_certifications": [],
        "safety_precautions": None,
        "extinguishing_agent": None,
        "hazardous_substances": [],
        "disposal_recycling": None,
        "collection_symbols": [],
        "documents": [],
    },
    "9875513-04162": {  # long text, mixed Chinese / English
        "is_mock_data": True,
        "model": "MOCK-長型號-LONG-MODEL-NAME-0162",
        "part_number": "MOCK-PN-0162.ABCDEFGHIJKLMNOPQRSTUV/REV-0001-LONG-PART-NUMBER",
        "label_version": "2.0-demo",
        "last_updated": "2026-12-04T08:30:00+00:00",
        "manufacturing_place": "示範地點 Demo Place（模擬）",
        "manufacturing_date": "2026-12-01",
        "manufacturer": "示範製造股份有限公司 Demo Manufacturing Ltd.（Mock Data，虛構）",
        "mass": "1.25",
        "mass_unit": "kg",
        "chemistry": "示範化學系統 Demo Chemistry（模擬）",
        "safety_precautions": ["示範文字（Mock），非操作指引。Demo text only, not an instruction."],
        "extinguishing_agent": "示範值 Demo value（模擬，非建議）",
        "disposal_recycling": LONG_TEXT,
        "collection_symbols": ["DEMO-SYMBOL-B（模擬）", "DEMO-SYMBOL-C (Mock)"],
        "documents": ["示範文件標題 Demo document（Mock，無檔案）"],
    },
}

records = []
for rec in legacy:
    extra = mock[rec["product_sn"]]
    out = dict(rec)
    if extra:
        out.update(extra)
    records.append(out)

text = json.dumps(records, indent=4, ensure_ascii=False) + "\n"
out_path = Path(sys.argv[1])
out_path.write_bytes(text.encode("utf-8"))
print(f"wrote {out_path} ({len(text.encode('utf-8'))} bytes), long text {len(LONG_TEXT)} chars")
