"""
parse_results.py - Đọc kết quả benchmark k6 và in báo cáo

Chạy:
    python benchmark\parse_results.py

Hỗ trợ:
    - JSON Summary từ handleSummary() của k6
    - Trích xuất:
        Throughput
        Error Rate
        HTTP Response Time:
            Min, Avg, p50, p90, p95, Max
        Solver Time:
            Min, Avg, p50, p90, p95, Max
"""

import os
import json
import glob
from collections import defaultdict


# ============================================================
# NHẬN DẠNG FORMAT FILE
# ============================================================

def detect_format(path):
    """Phân biệt JSONL streaming và JSON summary."""

    try:
        with open(path, "r", encoding="utf-8") as f:
            first = f.readline().strip()

        try:
            obj = json.loads(first)

            if "type" in obj and "metric" in obj:
                return "jsonl"

        except Exception:
            pass

        return "summary"

    except Exception:
        return "unknown"


# ============================================================
# ĐỌC JSON SUMMARY
# ============================================================

def parse_summary(path):

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ============================================================
# TRÍCH XUẤT METRICS
# ============================================================

def extract_metrics(data):

    try:

        metrics = data["metrics"]

        # ----------------------------------------------------
        # THROUGHPUT
        # ----------------------------------------------------

        throughput = (
            metrics
            .get("iterations", {})
            .get("values", {})
            .get("rate", 0)
        )

        # ----------------------------------------------------
        # ERROR RATE
        # ----------------------------------------------------

        error_rate = (
            metrics
            .get("error_rate", {})
            .get("values", {})
            .get("rate", 0)
            * 100
        )

        # ----------------------------------------------------
        # HTTP RESPONSE TIME
        # ----------------------------------------------------

        opt_key = "http_req_duration{endpoint:optimize}"

        if opt_key in metrics:
            api = metrics[opt_key]
        else:
            api = metrics.get("http_req_duration", {})

        http_values = api.get("values", {})

        # ----------------------------------------------------
        # SOLVER TIME
        # ----------------------------------------------------

        solver = metrics.get("solver_time_ms", {})
        solver_values = solver.get("values", {})

        sample_n = (
            int(solver_values.get("count", 0))
            if "count" in solver_values
            else None
        )

        return {

            # ============================
            # GENERAL
            # ============================

            "throughput": throughput,
            "error_rate": error_rate,
            "sample_n": sample_n,

            # ============================
            # HTTP RESPONSE TIME
            # ============================

            "resp_min": http_values.get("min", 0),
            "resp_avg": http_values.get("avg", 0),
            "resp_p50": http_values.get("med", 0),
            "resp_p90": http_values.get("p(90)", 0),
            "resp_p95": http_values.get("p(95)", 0),
            "resp_max": http_values.get("max", 0),

            # ============================
            # SOLVER TIME (ĐÃ ĐỒNG BỘ ĐẦY ĐỦ 6 CHỈ SỐ)
            # ============================

            "solver_min": solver_values.get("min", 0),
            "solver_avg": solver_values.get("avg", 0),
            "solver_p50": solver_values.get("med", 0),
            "solver_p90": solver_values.get("p(90)", 0),
            "solver_p95": solver_values.get("p(95)", 0),
            "solver_max": solver_values.get("max", 0),
        }

    except (KeyError, TypeError) as e:

        print(
            "  [WARN] Khong trich xuat duoc metrics: "
            + str(e)
        )

        return None


# ============================================================
# LẤY FILE MỚI NHẤT
# ============================================================

def get_latest_file(pattern):

    files = [
        f
        for f in glob.glob(pattern)
        if not f.endswith(".log")
    ]

    return (
        max(files, key=os.path.getctime)
        if files
        else None
    )


# ============================================================
# PARSE FILE
# ============================================================

def parse_file(path):

    if not path or not os.path.exists(path):
        return None

    fmt = detect_format(path)

    try:

        if fmt == "summary":

            data = parse_summary(path)

        else:

            print(
                "  [WARN] Khong nhan dang dinh dang: "
                + path
            )

            return None

        return extract_metrics(data)

    except Exception as e:

        print(
            "  [ERROR] "
            + path
            + ": "
            + str(e)
        )

        return None


# ============================================================
# MAIN
# ============================================================

def main():

    results_dir = os.path.join(
        os.path.dirname(__file__),
        "results"
    )

    scenarios = [
        "small",
        "medium",
        "large"
    ]

    backends = [
        "fastapi",
        "quarkus"
    ]

    results = defaultdict(dict)

    # ========================================================
    # QUÉT FILE
    # ========================================================

    print(
        "\nDang quet: "
        + results_dir
    )

    for backend in backends:

        for scenario in scenarios:

            latest = get_latest_file(
                os.path.join(
                    results_dir,
                    backend
                    + "_"
                    + scenario
                    + "_*.json"
                )
            )

            if latest:

                print(
                    "  ["
                    + backend
                    + "/"
                    + scenario
                    + "] "
                    + os.path.basename(latest)
                )

                metrics = parse_file(latest)

                if metrics:

                    results[backend][scenario] = metrics

            else:

                print(
                    "  ["
                    + backend
                    + "/"
                    + scenario
                    + "] Khong co file ket qua."
                )

    # ========================================================
    # HEADER
    # ========================================================

    W = 105

    sep = "=" * W

    print("\n" + sep)

    print(
        "BAO CAO KET QUA BENCHMARK".center(W)
    )

    print(sep)

    # ========================================================
    # BẢNG 5.1: THROUGHPUT + ERROR RATE
    # ========================================================

    print(
        "\n--- BANG 5.1: THROUGHPUT VA ERROR RATE ---"
    )

    print(
        "{:<12} | {:<10} | {:<12} | {:<10} | {:<10}".format(
            "Kich ban",
            "Backend",
            "req/s",
            "Error%",
            "n (mau)"
        )
    )

    print("-" * 65)

    for scenario in scenarios:

        for backend in backends:

            if scenario in results[backend]:

                m = results[backend][scenario]

                n = (
                    str(m["sample_n"])
                    if m["sample_n"]
                    else "N/A"
                )

                print(
                    "{:<12} | {:<10} | {:<12.4f} | {:<10.2f} | {}".format(
                        scenario,
                        backend,
                        m["throughput"],
                        m["error_rate"],
                        n
                    )
                )

    # ========================================================
    # BẢNG 5.2: HTTP RESPONSE TIME
    # ========================================================

    print(
        "\n--- BANG 5.2: THOI GIAN HTTP RESPONSE TIME (ms) ---"
    )

    print(
        "{:<12} | {:<10} | {:>10} | {:>10} | {:>10} | {:>10} | {:>10} | {:>10}".format(
            "Kich ban",
            "Backend",
            "Min",
            "Avg",
            "p50",
            "p90",
            "p95",
            "Max"
        )
    )

    print("-" * 105)

    for scenario in scenarios:

        for backend in backends:

            if scenario in results[backend]:

                m = results[backend][scenario]

                print(
                    "{:<12} | {:<10} | {:>10.2f} | {:>10.2f} | {:>10.2f} | {:>10.2f} | {:>10.2f} | {:>10.2f}".format(
                        scenario,
                        backend,
                        m["resp_min"],
                        m["resp_avg"],
                        m["resp_p50"],
                        m["resp_p90"],
                        m["resp_p95"],
                        m["resp_max"]
                    )
                )

    # ========================================================
    # BẢNG 5.3: SOLVER TIME (ĐÃ ĐỒNG BỘ ĐỊNH DẠNG VỚI BẢNG 5.2)
    # ========================================================

    print(
        "\n--- BANG 5.3: THOI GIAN THUAT TOAN VRP - SOLVER TIME (ms) ---"
    )

    print(
        "{:<12} | {:<10} | {:>10} | {:>10} | {:>10} | {:>10} | {:>10} | {:>10}".format(
            "Kich ban",
            "Backend",
            "Min",
            "Avg",
            "p50",
            "p90",
            "p95",
            "Max"
        )
    )

    print("-" * 105)

    for scenario in scenarios:

        for backend in backends:

            if scenario in results[backend]:

                m = results[backend][scenario]

                print(
                    "{:<12} | {:<10} | {:>10.2f} | {:>10.2f} | {:>10.2f} | {:>10.2f} | {:>10.2f} | {:>10.2f}".format(
                        scenario,
                        backend,
                        m["solver_min"],
                        m["solver_avg"],
                        m["solver_p50"],
                        m["solver_p90"],
                        m["solver_p95"],
                        m["solver_max"]
                    )
                )

    # ========================================================
    # KẾT THÚC
    # ========================================================

    print(
        "\n" + sep
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()