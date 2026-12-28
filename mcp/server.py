"""BD 药品管线数据查询 + 调研报告生成 MCP 服务（通用版）。

这是一个标准 MCP 服务，可接入任意支持 MCP 协议的 AI 平台（千问、Codex、豆包、Claude、WorkBuddy 等）。

功能：
1. 查询本地沉淀的药品管线结构化数据（CSV/JSON）
2. 基于数据 + 五段式框架生成 BD 市场调研报告

依赖：pip install mcp>=2
运行：python server.py
"""

import os
import sys
import csv
import json
import glob
from datetime import date
from typing import Any

from mcp.server.mcpserver import MCPServer

# 定位程序所在目录：兼容源码运行（__file__）与 PyInstaller 打包（sys.executable / frozen）
if getattr(sys, "frozen", False):
    _BASE = os.path.dirname(os.path.abspath(sys.executable))
else:
    _BASE = os.path.dirname(os.path.abspath(__file__))

# 数据目录：默认程序同级 data/，可用 DATA_DIR 覆盖
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(_BASE, "data"))
DATA_DIR = os.path.abspath(DATA_DIR)

mcp = MCPServer(name="bd-drug-data", title="BD 药品管线数据查询与调研报告")


# ---------- 数据读取 ----------

def _list_data_files() -> list[str]:
    files = []
    for p in ("*.csv", "*.json"):
        files.extend(glob.glob(os.path.join(DATA_DIR, "**", p), recursive=True))
    return sorted(files)


def _load_csv(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _load_json(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _load_dataset(path: str) -> list[dict]:
    if path.endswith(".csv"):
        return _load_csv(path)
    data = _load_json(path)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("records", "data", "items"):
            if key in data and isinstance(data[key], list):
                return data[key]
    return []


def _read_all() -> list[dict]:
    records: list[dict] = []
    for path in _list_data_files():
        try:
            for rec in _load_dataset(path):
                if isinstance(rec, dict):
                    rec = dict(rec)
                    rec.setdefault("_source", os.path.basename(path))
                    records.append(rec)
        except Exception:
            continue
    return records


def _to_text(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def _match(record: dict, value: str | None, keys: tuple[str, ...]) -> bool:
    if not value:
        return True
    v = value.lower()
    for k in keys:
        if v in str(record.get(k, "") or "").lower():
            return True
    return False


# ---------- 工具：查询 ----------

@mcp.tool(description="列出本地已沉淀的药品数据文件（CSV/JSON），含每个文件的记录数与路径。")
def list_datasets() -> str:
    out = []
    for path in _list_data_files():
        try:
            n = len(_load_dataset(path))
        except Exception:
            n = -1
        out.append({"file": os.path.basename(path), "records": n, "path": path})
    if not out:
        return _to_text({"message": "暂无数据文件", "hint": "先用 scripts/sink_yaozh_data.py 沉淀数据", "data_dir": DATA_DIR})
    return _to_text({"datasets": out, "data_dir": DATA_DIR})


@mcp.tool(description="列出数据集中所有可用字段名。")
def list_fields() -> str:
    fields: list[str] = []
    for rec in _read_all():
        for k in rec.keys():
            if k not in fields:
                fields.append(k)
    return _to_text({"fields": fields})


@mcp.tool(description="按药品名/剂型/厂家/状态查询本地药品管线数据，返回获批厂家、在研企业、医保类别、集采价/挂网价、首次获批时间、到期时间等。")
def query_drug(
    drug: str | None = None,
    dosage_form: str | None = None,
    company: str | None = None,
    status: str | None = None,
    limit: int = 100,
) -> str:
    records = _read_all()
    matched = [
        r for r in records
        if _match(r, drug, ("药品名", "drug", "通用名", "name", "商品名"))
    ]
    if dosage_form:
        matched = [r for r in matched if _match(r, dosage_form, ("剂型", "dosage_form", "dosage"))]
    if company:
        matched = [r for r in matched if _match(r, company, ("厂家", "生产企业", "company"))]
    if status:
        matched = [r for r in matched if _match(r, status, ("状态", "status"))]
    result = matched[:limit]
    return _to_text({"count": len(result), "total_matched": len(matched), "records": result})


# ---------- 工具：报告生成 ----------

@mcp.tool(
    description=(
        "基于本地药品管线数据，按五段式框架（管线信息/市场销售/线上销售情况/竞品对比/总结）"
        "生成 BD 市场调研报告草稿。仅使用已沉淀的数据；缺少销售/社媒数据时在报告中标注缺失。"
    )
)
def generate_report(drug: str, include_competitors: bool = True) -> str:
    """生成调研报告草稿。

    Args:
        drug: 药品通用名/商品名
        include_competitors: 是否包含竞品对比段
    """
    records = _read_all()
    target = [
        r for r in records
        if _match(r, drug, ("药品名", "drug", "通用名", "name", "商品名"))
    ]

    if not target:
        return _to_text({
            "error": f"未找到药品「{drug}」的数据",
            "hint": "请先用 query_drug 确认药品名，或先沉淀数据",
        })

    # 汇总管线信息
    dosage_forms = sorted({r.get("剂型", "未知") for r in target})
    companies = [r.get("生产企业") or r.get("厂家", "未知") for r in target]
    in_use = [r for r in target if _match(r, "在用", ("状态", "status"))]
    insurance = sorted({r.get("医保类别", "未知") for r in target})
    rx_type = sorted({r.get("处方类型", "未知") for r in target})
    prices = [r.get("集采价") or r.get("挂网价", "") for r in target]
    prices = [p for p in prices if p]
    first_approvals = [r.get("首次获批时间", "") for r in target]
    expiries = [r.get("到期时间", "") for r in target]

    report_lines = [
        f"# {drug} 市场调研报告（草稿）",
        f"> 生成日期：{date.today().isoformat()}",
        "",
        "## 一、管线信息",
        "",
        f"- 剂型：{('、'.join(dosage_forms)) if dosage_forms else '未知'}",
        f"- 药品属性：{('、'.join(rx_type)) if rx_type else '未知'}，医保 {('、'.join(insurance)) if insurance else '未知'}",
        f"- 获批厂家数（在用）：{len(in_use)} 家；厂家：{('、'.join(dict.fromkeys(companies))) if companies else '未知'}",
    ]
    if first_approvals:
        report_lines.append(f"- 首次获批时间：{('、'.join(sorted(set(a for a in first_approvals if a))))}")
    if expiries:
        exp_list = sorted(set(e for e in expiries if e))
        report_lines.append(f"- 到期时间：{('、'.join(exp_list))}")
    if prices:
        report_lines.append(f"- 价格（集采/挂网）：{('、'.join(sorted(set(prices))))}")

    report_lines += [
        "",
        "## 二、市场/销售情况",
        "",
        "> ⚠️ 销售数据缺失，请补充摩熵数据（销售额、渠道分布、各企业份额）。",
        "",
        "## 三、线上销售情况",
        "",
        "> ⚠️ 线上在售数据缺失，请通过 JustOneAPI 抓取电商平台数据补充；消费者评价需检索小红书/抖音。",
        "",
    ]

    if include_competitors:
        report_lines += [
            "## 四、竞品对比",
            "",
            "> ⚠️ 需筛选同适应症、同剂型产品后补充：厂家数、在研情况、OTC/处方、临床、消费者评价五维度对比。",
            "",
        ]

    report_lines += [
        "## 五、总结",
        "",
        "### 产品情况",
        "",
        f"- {drug} 共 {len(in_use)} 家在用获批厂家，剂型 {'、'.join(dosage_forms) if dosage_forms else '未知'}",
        "",
        "### 机会 / 风险 / 建议",
        "",
        "> 待结合完整数据补充。",
    ]

    return "\n".join(report_lines)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    mcp.run()
