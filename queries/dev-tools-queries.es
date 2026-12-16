# Paste this file into Kibana > Dev Tools and run queries one at a time (Ctrl+Enter).
# Or run all of them from a terminal: python queries/run_queries.py

# ---------- Basics ----------

# Q1. Is the cluster healthy?
GET _cluster/health

# Q2. How many orders were loaded?
GET orders/_count

# Q3. What are the field types?
GET orders/_mapping

# Q4. The 5 most recent orders
GET orders/_search
{
  "size": 5,
  "sort": [{ "@timestamp": "desc" }]
}

# ---------- Search ----------

# Q5. Full-text search: "match" analyses the text, so "shoes" finds "Running Shoes"
GET orders/_search
{
  "size": 3,
  "query": { "match": { "product": "shoes" } }
}

# Q6. Exact value: "term" on a keyword field
GET orders/_search
{
  "size": 3,
  "query": { "term": { "city": "Pune" } }
}

# Q7. Typo-tolerant search
GET orders/_search
{
  "size": 3,
  "query": { "match": { "product": { "query": "wireles earbud", "fuzziness": "AUTO" } } }
}

# Q8. Combined conditions: big UPI orders for Electronics that were not cancelled
GET orders/_search
{
  "size": 5,
  "query": {
    "bool": {
      "filter": [
        { "term": { "category": "Electronics" } },
        { "term": { "payment_method": "UPI" } },
        { "range": { "total_amount": { "gte": 20000 } } }
      ],
      "must_not": [{ "term": { "order_status": "Cancelled" } }]
    }
  },
  "sort": [{ "total_amount": "desc" }]
}

# Q9. Date range: festive season orders
GET orders/_count
{
  "query": { "range": { "@timestamp": { "gte": "2026-10-01", "lt": "2026-12-01", "time_zone": "+05:30" } } }
}

# Q10. Geo search: orders within 200 km of Mumbai
GET orders/_count
{
  "query": { "geo_distance": { "distance": "200km", "location": { "lat": 19.076, "lon": 72.8777 } } }
}

# ---------- Aggregations (the numbers behind the dashboard) ----------

# Q11. Net revenue by category (cancelled and returned orders excluded)
GET orders/_search
{
  "size": 0,
  "query": { "bool": { "must_not": { "terms": { "order_status": ["Cancelled", "Returned"] } } } },
  "aggs": {
    "by_category": {
      "terms": { "field": "category", "order": { "revenue": "desc" } },
      "aggs": {
        "revenue": { "sum": { "field": "total_amount" } },
        "avg_order_value": { "avg": { "field": "total_amount" } }
      }
    }
  }
}

# Q12. Monthly sales trend with a running total
GET orders/_search
{
  "size": 0,
  "aggs": {
    "per_month": {
      "date_histogram": { "field": "@timestamp", "calendar_interval": "month", "time_zone": "+05:30" },
      "aggs": {
        "revenue": { "sum": { "field": "total_amount" } },
        "running_total": { "cumulative_sum": { "buckets_path": "revenue" } }
      }
    }
  }
}

# Q13. Top 3 cities, and the best product in each
GET orders/_search
{
  "size": 0,
  "aggs": {
    "top_cities": {
      "terms": { "field": "city", "size": 3, "order": { "revenue": "desc" } },
      "aggs": {
        "revenue": { "sum": { "field": "total_amount" } },
        "best_product": {
          "terms": { "field": "product.keyword", "size": 1, "order": { "sales": "desc" } },
          "aggs": { "sales": { "sum": { "field": "total_amount" } } }
        }
      }
    }
  }
}

# Q14. Statistics, percentiles and unique customers
GET orders/_search
{
  "size": 0,
  "aggs": {
    "order_value_stats": { "stats": { "field": "total_amount" } },
    "order_value_percentiles": { "percentiles": { "field": "total_amount", "percents": [50, 90, 99] } },
    "unique_customers": { "cardinality": { "field": "customer_id" } }
  }
}

# Q15. Do slow deliveries get lower ratings?
GET orders/_search
{
  "size": 0,
  "query": { "exists": { "field": "rating" } },
  "aggs": {
    "by_delivery_days": {
      "histogram": { "field": "delivery_days", "interval": 1 },
      "aggs": { "avg_rating": { "avg": { "field": "rating" } } }
    }
  }
}

# Q16. The same kind of analysis in ES|QL, Elastic's piped query language
POST _query?format=txt
{
  "query": "FROM orders | STATS orders = COUNT(*), revenue = SUM(total_amount) BY payment_method | SORT revenue DESC"
}
