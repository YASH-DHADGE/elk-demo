# E-commerce Sales Analytics with the ELK Stack

Internship demo: Elasticsearch queries and a Kibana dashboard on a sample dataset.

The dataset is **synthetic**: 5,000 made-up Indian e-commerce orders (January to
November 2026), created by `data/generate_data.py`. Say so when you present it.

## 1. How it fits together

```
data/orders.csv  -->  Logstash  -->  Elasticsearch  -->  Kibana
   (raw data)        (parse and       (store, index,     (dashboard and
                      clean)           search)            Dev Tools)
```

| Part | Job | File in this project |
|---|---|---|
| Elasticsearch | Stores documents and answers queries | `logstash/templates/orders-template.json` (field types) |
| Logstash | Reads the CSV, converts types, sends to Elasticsearch | `logstash/pipeline/orders.conf` |
| Kibana | Charts, dashboard, query console | `kibana/build_dashboard.py` |
| Docker Compose | Starts all three together | `docker-compose.yml` |

## 2. Run it

You need Docker Desktop (running), Python 3, about 4 GB of free RAM and about
5 GB of disk. Close heavy applications first.

```powershell
cd E:\Blackcoffer\elk-demo
python data/generate_data.py        # creates data/orders.csv
docker compose up -d                # first run downloads the images
python kibana/build_dashboard.py    # waits for Kibana, then creates the dashboard
python queries/run_queries.py       # runs all queries, saves queries/results.txt
```

Loading takes a minute or two after startup. Check progress:

```powershell
curl.exe http://localhost:9200/orders/_count     # should reach 5000
```

Then open:

- Dashboard: <http://localhost:5601/app/dashboards#/view/sales-overview-dashboard>
- Query console: <http://localhost:5601/app/dev_tools#/console>

Stop with `docker compose down`. Add `-v` to also delete the loaded data.

## 3. The queries

`queries/dev-tools-queries.es` has 16 queries. Paste it into Dev Tools and run
them one at a time.

| Queries | What they show |
|---|---|
| Q1–Q4 | Cluster health, document count, mapping, latest documents |
| Q5–Q7 | Full-text `match`, exact `term`, fuzzy search |
| Q8–Q10 | `bool` with filters, date range, geo distance |
| Q11–Q15 | Aggregations: terms, date histogram, cumulative sum, nested, stats, percentiles, cardinality |
| Q16 | ES\|QL |

Ideas worth understanding:

- **text and keyword.** `product` is `text`, so it can be searched word by word.
  `product.keyword` keeps the whole value, so it can be grouped and sorted.
- **query and filter context.** `match` scores results by relevance. Clauses
  inside `filter` only answer yes or no, and can be cached.
- **`size: 0`.** Return only the aggregation results, not the documents.
- **Mapping first.** A field stored with the wrong type cannot be changed in
  place; you create a new index and reindex.

## 4. The dashboard

| Panel | Chart type | Question it answers |
|---|---|---|
| Net revenue, Total orders, Average order value, Average rating | Metric | How is the business doing overall? |
| Monthly net revenue | Area | When do sales peak? |
| Orders by payment method | Donut | How do customers pay? |
| Net revenue by category | Bar | What sells? |
| Top cities by net revenue | Horizontal bar | Where do we sell? |
| Order status by month | Stacked bar | How many orders are cancelled or returned? |
| Top 10 products | Table | Which products matter most? |

Net revenue leaves out cancelled and returned orders. Total orders and average
order value count every order.

### What the dashboard shows

| Finding | Where to see it |
|---|---|
| Net revenue is about ₹1.23 crore from 5,000 orders | Metric panels |
| Electronics brings about 62% of net revenue | Net revenue by category, Q11 |
| October and November have about 75% more orders per month than January to September, but only about 40% more order value, because discounts are deeper | Order status by month, Q12 |
| UPI is used for about 45% of orders | Payment donut, Q16 |
| Average rating falls from about 4.2 to 3.4 when delivery takes 5 days or more | Q15 |

These patterns were built into the data generator. Present them as a
demonstration of the analysis, not as real business results.

### Build one chart yourself

Do this before you present, so you can do it live if asked.

1. Open the dashboard and click **Edit**, then **Create visualization**.
2. Check that the data view is **Orders**.
3. Drag `state` to the middle of the screen.
4. Click the vertical axis, choose **Sum**, field `total_amount`.
5. Click **Save and return**, then **Save**.

Then try **Controls > Add control** for `category` and `city`, which gives the
dashboard dropdown filters. Clicking a bar or donut slice also filters every panel.

## 5. Suggested 5-minute demo

1. Show the architecture diagram above (30 seconds).
2. Show `orders.conf`: input, filter, output (1 minute).
3. In Dev Tools run Q5, Q8, Q11 and Q12 (1.5 minutes).
4. Open the dashboard, state two or three findings, click a city to filter (1.5 minutes).
5. Say what you would add for real use: security, more than one node, Filebeat
   for live data, index lifecycle policies (30 seconds).

## 6. Questions you may be asked

- **What is an index, a document, a mapping?** A collection of documents; one
  JSON record; the field types.
- **What is a shard and a replica?** A shard is a slice of an index. A replica is
  a copy of a shard on another node. This demo has one node, so replicas are 0.
- **Why Logstash, not a script?** It has ready-made inputs, filters and outputs,
  and keeps running as new data arrives.
- **How are duplicates avoided?** `document_id => "%{order_id}"`, so loading the
  same order again overwrites it.
- **ELK versus Elastic Stack?** Elastic Stack is ELK plus Beats and Elastic Agent.

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `failed to connect to the docker API` | Start Docker Desktop and wait until it says it is running |
| A container exits with code 137 | Out of memory: close other applications, then `docker compose up -d` |
| Dashboard is empty | Set the time range to 1 Jan 2026 to 30 Nov 2026 |
| Count stays below 5000 | `docker compose logs logstash` |
| Port 9200 or 5601 is in use | Stop the other program, or change the left-hand port in `docker-compose.yml` (and the URL in the Python scripts) |

## 8. Using a different dataset

Replace the CSV, then update the column list in `orders.conf`, the field types in
`orders-template.json`, and the field names in the queries and dashboard script.
Run `docker compose down -v` before reloading.
