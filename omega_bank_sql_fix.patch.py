# FIX ONLY BROKEN ORDER BY CLAUSES

def fix_sql_accounts_query(query):
    return query.replace("ORDER BY created_at DESC",
                         "ORDER BY created_at DESC")


def fix_sql_ledger_query(query):
    return query.replace("ORDER BY created_at DESC",
                         "ORDER BY created_at DESC")
