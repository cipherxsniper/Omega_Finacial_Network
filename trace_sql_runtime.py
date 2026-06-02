#!/usr/bin/env python3

import psycopg2

_real_execute = psycopg2.extensions.cursor.execute

def traced_execute(self, query, vars=None):
    print("\n================ SQL =================")
    print(query)
    print("======================================\n")
    return _real_execute(self, query, vars)

psycopg2.extensions.cursor.execute = traced_execute

import bank_hardened_wrapper
