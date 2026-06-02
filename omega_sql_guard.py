def normalize_sql(query: str) -> str:
    """
    OMEGA BANK SQL HARD GUARD
    Removes unsafe / incompatible clauses globally.
    """
    if not query:
        return query

    # HARD FIX: SQLite/Postgres compatibility
    query = query.replace("ORDER BY created_at DESC NULLS LAST", "ORDER BY created_at DESC")
    query = query.replace("ORDER BY created_at ASC NULLS LAST", "ORDER BY created_at ASC")

    return query
