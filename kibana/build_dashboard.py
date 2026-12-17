"""Create the data view, ten Lens charts, two filter controls and the dashboard.

Writes kibana/dashboard.ndjson and imports it through Kibana's saved objects API.
The same file can be imported by hand: Stack Management > Saved Objects > Import.
"""
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

KIBANA = "http://localhost:5601"
ES = "http://localhost:9200"
HERE = Path(__file__).parent
DATA_VIEW = "orders-data-view"
DASHBOARD = "sales-overview-dashboard"
NET = "not order_status : (Cancelled or Returned)"


def metric(op, label, field="___records___", decimals=0, kql=None):
    column = {"operationType": op, "sourceField": field, "label": label, "customLabel": True,
              "dataType": "number", "isBucketed": False, "scale": "ratio",
              "params": {"format": {"id": "number", "params": {"decimals": decimals}}}}
    if kql:
        column["filter"] = {"language": "kuery", "query": kql}
    return column


def terms(field, label, order_by, size):
    return {"operationType": "terms", "sourceField": field, "label": label, "customLabel": True,
            "dataType": "string", "isBucketed": True, "scale": "ordinal",
            "params": {"size": size, "orderBy": {"type": "column", "columnId": order_by},
                       "orderDirection": "desc", "otherBucket": False, "missingBucket": False,
                       "parentFormat": {"id": "terms"}}}


def monthly():
    return {"operationType": "date_histogram", "sourceField": "@timestamp", "label": "Month",
            "customLabel": True, "dataType": "date", "isBucketed": True, "scale": "interval",
            "params": {"interval": "1M", "includeEmptyRows": True}}


def lens(object_id, title, chart, columns, visualization):
    return {
        "type": "lens", "id": object_id,
        "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "8.9.0",
        "attributes": {
            "title": title, "visualizationType": chart,
            "state": {
                "datasourceStates": {"formBased": {"layers": {"layer1": {
                    "columns": columns, "columnOrder": list(columns), "incompleteColumns": {}}}}},
                "visualization": visualization,
                "query": {"language": "kuery", "query": ""},
                "filters": [],
            },
        },
        "references": [{"type": "index-pattern", "id": DATA_VIEW,
                        "name": "indexpattern-datasource-layer-layer1"}],
    }


def big_number(object_id, title, column):
    return lens(object_id, title, "lnsMetric", {"y": column},
                {"layerId": "layer1", "layerType": "data", "metricAccessor": "y"})


def xy(object_id, title, series, columns, split=None):
    layer = {"layerId": "layer1", "layerType": "data", "seriesType": series,
             "xAccessor": "x", "accessors": ["y"]}
    if split:
        layer["splitAccessor"] = split
    return lens(object_id, title, "lnsXY", columns, {
        "preferredSeriesType": series, "layers": [layer],
        "legend": {"isVisible": bool(split), "position": "right"},
        "valueLabels": "hide"})


def charts():
    """Return (saved object, grid position) pairs. The grid is 48 units wide."""
    revenue = metric("sum", "Net revenue (INR)", "total_amount", kql=NET)
    return [
        (big_number("kpi-revenue", "Net revenue", revenue), (0, 0, 12, 7)),
        (big_number("kpi-orders", "Total orders", metric("count", "Orders")), (12, 0, 12, 7)),
        (big_number("kpi-aov", "Average order value",
                    metric("average", "Avg order value (INR)", "total_amount")), (24, 0, 12, 7)),
        (big_number("kpi-rating", "Average rating",
                    metric("average", "Avg rating (out of 5)", "rating", decimals=2)), (36, 0, 12, 7)),
        (xy("revenue-trend", "Monthly net revenue", "area",
            {"x": monthly(), "y": revenue}), (0, 7, 32, 14)),
        (lens("payment-split", "Orders by payment method", "lnsPie",
              {"x": terms("payment_method", "Payment method", "y", 5), "y": metric("count", "Orders")},
              {"shape": "donut", "layers": [{
                  "layerId": "layer1", "layerType": "data", "primaryGroups": ["x"], "metrics": ["y"],
                  "numberDisplay": "percent", "categoryDisplay": "default",
                  "legendDisplay": "show"}]}), (32, 7, 16, 14)),
        (xy("category-revenue", "Net revenue by category", "bar",
            {"x": terms("category", "Category", "y", 10), "y": revenue}), (0, 21, 24, 14)),
        (xy("city-revenue", "Top cities by net revenue", "bar_horizontal",
            {"x": terms("city", "City", "y", 10), "y": revenue}), (24, 21, 24, 14)),
        (xy("status-by-month", "Order status by month", "bar_stacked",
            {"x": monthly(), "s": terms("order_status", "Status", "y", 4),
             "y": metric("count", "Orders")}, split="s"), (0, 35, 24, 15)),
        (lens("top-products", "Top 10 products", "lnsDatatable",
              {"x": terms("product.keyword", "Product", "y", 10), "y": revenue,
               "units": metric("sum", "Units ordered", "quantity"),
               "rating": metric("average", "Avg rating", "rating", decimals=2)},
              {"layerId": "layer1", "layerType": "data",
               "columns": [{"columnId": c} for c in ("x", "y", "units", "rating")]}),
         (24, 35, 24, 15)),
    ]


def controls():
    """Dropdown filters shown above the charts, with the references they need."""
    panels, references = {}, []
    for order, (field, title) in enumerate([("category", "Category"), ("city", "City")]):
        key = f"control-{field}"
        panels[key] = {"type": "optionsListControl", "order": order, "width": "medium", "grow": True,
                       "explicitInput": {"id": key, "fieldName": field, "title": title,
                                         "selectedOptions": []}}
        references.append({"type": "index-pattern", "id": DATA_VIEW,
                           "name": f"controlGroup_{key}:optionsListDataView"})
    group = {"chainingSystem": "HIERARCHICAL", "controlStyle": "oneLine",
             "ignoreParentSettingsJSON": json.dumps(
                 {"ignoreFilters": False, "ignoreQuery": False,
                  "ignoreTimerange": False, "ignoreValidations": False}),
             "panelsJSON": json.dumps(panels)}
    return group, references


def saved_objects():
    data_view = {
        "type": "index-pattern", "id": DATA_VIEW,
        "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "8.0.0",
        "attributes": {"title": "orders", "name": "Orders", "timeFieldName": "@timestamp"},
        "references": [],
    }
    objects, panels, references = [data_view], [], []
    for number, (chart, (x, y, w, h)) in enumerate(charts(), start=1):
        key = str(number)
        objects.append(chart)
        panels.append({"type": "lens", "panelIndex": key, "panelRefName": f"panel_{key}",
                       "gridData": {"x": x, "y": y, "w": w, "h": h, "i": key},
                       "embeddableConfig": {}})
        references.append({"type": "lens", "id": chart["id"], "name": f"{key}:panel_{key}"})
    control_group, control_references = controls()
    objects.append({
        "type": "dashboard", "id": DASHBOARD,
        "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "8.9.0",
        "attributes": {
            "title": "E-commerce Sales Overview",
            "description": "Synthetic Indian e-commerce orders, Jan to Nov 2026",
            "panelsJSON": json.dumps(panels),
            "controlGroupInput": control_group,
            "optionsJSON": json.dumps({"useMargins": True, "syncColors": False,
                                       "hidePanelTitles": False}),
            "timeRestore": True,
            "timeFrom": "2025-12-31T18:30:00.000Z",
            "timeTo": "2026-11-30T18:29:59.999Z",
            "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps(
                {"query": {"language": "kuery", "query": ""}, "filter": []})},
        },
        "references": references + control_references,
    })
    return objects


def wait_for_kibana(seconds=300):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{KIBANA}/api/status", timeout=10) as response:
                if json.load(response)["status"]["overall"]["level"] == "available":
                    return
        except (OSError, KeyError, ValueError):
            pass
        time.sleep(5)
    sys.exit("Kibana did not become ready. Check: docker compose logs kibana")


def import_file(path):
    boundary = uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"{path.name}\"\r\nContent-Type: application/ndjson\r\n\r\n").encode()
    body += path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(
        f"{KIBANA}/api/saved_objects/_import?overwrite=true", data=body, method="POST",
        headers={"kbn-xsrf": "true", "Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"Import failed ({error.code}): {error.read().decode()}")


def main():
    path = HERE / "dashboard.ndjson"
    path.write_text("".join(json.dumps(o) + "\n" for o in saved_objects()), encoding="utf-8")
    print(f"Wrote {path}")
    print("Waiting for Kibana...")
    wait_for_kibana()
    result = import_file(path)
    if not result.get("success"):
        sys.exit(f"Import failed: {json.dumps(result.get('errors'), indent=2)}")
    print(f"Imported {result['successCount']} objects.")
    print(f"Dashboard: {KIBANA}/app/dashboards#/view/{DASHBOARD}")


if __name__ == "__main__":
    main()
