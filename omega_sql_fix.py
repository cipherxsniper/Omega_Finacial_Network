def safe_order_query(base_query):
    # SQLite-safe fallback
    return base_query.replace("NULLS LAST", "")
