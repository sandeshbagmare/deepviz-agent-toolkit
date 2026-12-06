from pathlib import Path
from deepviz.models import ChartSpec
from deepviz.render import render

rows = []
regions = ("North", "South", "East", "West")
for i in range(40):
    rows.append({
        "order_id": 1000 + i,
        "region": regions[i % 4],
        "revenue": round(20 + (i * 37) % 90 + i * 0.5, 2),
        "latency_ms": 80 + (i * 53) % 400,
    })
root = Path(r"C:\Users\bagma\AppData\Local\Temp\opencode\review-pr-168-visual")
for label, x, y in (("before", "revenue", "latency_ms"), ("after", "order_id", "revenue")):
    result = render(
        rows,
        ChartSpec(kind="line", x=x, y=y, aggregation="auto", width=900, height=560),
        engine="matplotlib",
        output_dir=root / label,
    )
    print(label, f"x={x}", f"y={y}", f"input={result.input_count}", f"output={result.output_count}")
    for path in result.paths:
        print(path)
