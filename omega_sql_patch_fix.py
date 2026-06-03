def fix_sql(query: str):
    # SQLite-safe cleanup
    query = query.replace("NULLS LAST", "")
    query = query.replace("ORDER BY created_at DESC", "ORDER BY created_at DESC")
    return query
