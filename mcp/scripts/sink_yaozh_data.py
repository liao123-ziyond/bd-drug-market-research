"""药智 MCP 结果自动沉淀脚本。

把药智 MCP 调用返回的原始 JSON 结果，自动转换为结构化 CSV 数据集，
供 MCP 服务（server.py）查询复用，避免重复调用药智 API。

用法：
    python scripts/sink_yaozh_data.py <原始JSON或目录> [-o 输出.csv] [--append]

示例：
    # 单个 JSON 文件（药智 MCP 某次调用返回）
    python scripts/sink_yaozh_data.py raw/阿普米司特_上市批文.json -o data/drug_pipeline.csv

    # 一个目录下所有 JSON（批量沉淀）
    python scripts/sink_yaozh_data.py raw/ -o data/drug_pipeline.csv --append

说明：
- 原始 JSON 可以是 list[dict]，或 {records:[...]} / {data:[...]} / {list:[...]} 等包装结构
- 脚本会自动识别常见字段名（中英文），映射到统一的数据契约字段
"""

import os
import sys
import csv
import json
import glob

# 统一数据契约字段（与 server.py 的查询字段一致）
CONTRACT_FIELDS = [
    "药品名", "剂型", "厂家", "生产企业", "状态",
    "医保类别", "处方类型", "首次获批时间", "到期时间",
    "集采价", "挂网价", "在研阶段", "规格", "适应症",
]

# 常见字段名 → 契约字段 的映射（中英文、别名）
FIELD_MAP = {
    # 药品名
    "药品名": "药品名", "药品名称": "药品名", "通用名": "药品名", "通用名称": "药品名",
    "drug": "药品名", "name": "药品名", "drug_name": "药品名", "product_name": "药品名",
    "商品名": "药品名", "brand_name": "药品名",
    # 剂型
    "剂型": "剂型", "dosage": "剂型", "dosage_form": "剂型", "formulation": "剂型",
    # 厂家 / 生产企业
    "厂家": "厂家", "生产企业": "生产企业", "企业名称": "生产企业", "company": "生产企业",
    "manufacturer": "生产企业", "company_name": "生产企业",
    # 状态
    "状态": "状态", "status": "状态", "批准状态": "状态",
    # 医保
    "医保类别": "医保类别", "医保": "医保类别", "insurance": "医保类别",
    "医保类型": "医保类别", "medical_insurance": "医保类别",
    # 处方类型
    "处方类型": "处方类型", "处方药": "处方类型", "rx_type": "处方类型",
    "处方": "处方类型", "otc_or_rx": "处方类型",
    # 首次获批时间
    "首次获批时间": "首次获批时间", "获批时间": "首次获批时间", "批准日期": "首次获批时间",
    "approval_date": "首次获批时间", "first_approval": "首次获批时间", "上市日期": "首次获批时间",
    # 到期时间
    "到期时间": "到期时间", "专利到期": "到期时间", "专利到期时间": "到期时间",
    "expiry_date": "到期时间", "patent_expiry": "到期时间", "批文到期": "到期时间",
    # 集采价
    "集采价": "集采价", "集采价格": "集采价", "procurement_price": "集采价",
    "中标价": "集采价", "集采中标价": "集采价",
    # 挂网价
    "挂网价": "挂网价", "挂网价格": "挂网价", "listing_price": "挂网价", "网销价": "挂网价",
    # 在研阶段
    "在研阶段": "在研阶段", "研发阶段": "在研阶段", "临床阶段": "在研阶段",
    "phase": "在研阶段", "stage": "在研阶段", "在研情况": "在研阶段",
    # 规格
    "规格": "规格", "specification": "规格", "spec": "规格",
    # 适应症
    "适应症": "适应症", "indication": "适应症", "indications": "适应症",
}


def load_records(path: str) -> list[dict]:
    """加载原始 JSON，兼容多种包装结构。"""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict):
        for key in ("records", "data", "items", "list", "rows", "result", "results"):
            if key in data and isinstance(data[key], list):
                return [r for r in data[key] if isinstance(r, dict)]
        # 单条记录
        return [data]
    return []


def normalize_record(rec: dict) -> dict:
    """把一条原始记录映射到统一契约字段。"""
    out = {f: "" for f in CONTRACT_FIELDS}
    for key, val in rec.items():
        target = FIELD_MAP.get(key)
        if target is None:
            # 尝试大小写不敏感匹配
            target = FIELD_MAP.get(key.lower()) or FIELD_MAP.get(key.strip())
        if target:
            out[target] = "" if val is None else str(val)
    return out


def collect_files(src: str) -> list[str]:
    if os.path.isdir(src):
        files = glob.glob(os.path.join(src, "**", "*.json"), recursive=True)
        return sorted(files)
    return [src]


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)

    src = args[0]
    out_path = None
    append = False
    i = 1
    while i < len(args):
        if args[i] == "-o" and i + 1 < len(args):
            out_path = args[i + 1]
            i += 2
        elif args[i] == "--append":
            append = True
            i += 1
        else:
            i += 1

    if out_path is None:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "drug_pipeline.csv")
        out_path = os.path.abspath(out_path)

    files = collect_files(src)
    if not files:
        print(f"未找到 JSON 文件：{src}")
        sys.exit(1)

    all_records: list[dict] = []
    for f in files:
        try:
            recs = load_records(f)
        except Exception as e:
            print(f"[跳过] {f}：解析失败 {e}")
            continue
        for rec in recs:
            all_records.append(normalize_record(rec))
        print(f"[读取] {f}：{len(recs)} 条")

    if not all_records:
        print("没有可沉淀的记录")
        sys.exit(1)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    write_header = (not append) or (not os.path.exists(out_path))

    with open(out_path, "a" if append else "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CONTRACT_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerows(all_records)

    print(f"\n✅ 已沉淀 {len(all_records)} 条记录 → {out_path}")
    print(f"   字段：{CONTRACT_FIELDS}")


if __name__ == "__main__":
    main()
