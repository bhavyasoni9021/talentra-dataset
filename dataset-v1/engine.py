"""Typed Parquet writer. Each table becomes a read-only view for its dependants."""
import argparse, csv, json, re, time, hashlib, sys
from pathlib import Path
import duckdb
BASE=Path(__file__).resolve().parent
model=json.loads((BASE/'model.json').read_text())
def sqltype(t,c):
 if c in ('latitude','longitude'):return 'DECIMAL(10,6)'
 if c in ('correlation_id',):return 'UUID'
 if c.startswith(('is_','can_')) or c in ('auto_renew','is_current'):return 'BOOLEAN'
 if c.endswith('currency_code'):return 'VARCHAR'
 if c.endswith('_at') or c in ('locked_until','action_timestamp','activity_timestamp','transaction_timestamp','effective_from','effective_to','last_seen_at'):return 'TIMESTAMPTZ'
 if c.endswith('_date') or c in ('date_of_birth','application_deadline','available_from','available_until'):return 'DATE'
 if c in ('start_time','end_time'):return 'TIME'
 if c in ('external_system_id','device_identifier_hash'):return 'VARCHAR'
 if c in ('amount','base_price','current_balance','fixed_price','balance_after','price','rating','rating_score','grade_value','grade_maximum','current_salary','expected_salary','offered_salary','minimum_salary','maximum_salary') or c.endswith(('_amount','_percentage')):return 'DECIMAL(18,2)'
 if c=='id' or c in model[t]['references'] or c in ('updated_by','created_by','entity_id','reference_id','records_processed','credits_consumed','maximum_score','score','sort_order','version_number','attempt_number','position_number','round_number','scoring_version','max_users','max_devices_per_user','entitlement_limit','total_recipients') or c.endswith(('_months','_hours','_minutes','_count','_number')) and c not in ('phone_number','invoice_number','ticket_number'):return 'BIGINT'
 return 'VARCHAR'
def columns(t):
 m=model[t]
 extra=['created_at','updated_at'] if m['module']==11 else ['is_active','created_at','created_by','updated_at','updated_by','deleted_at']
 return list(dict.fromkeys(m['columns']+extra))
def refs(t):
 d=dict(model[t]['references'])
 if model[t]['module']!=11:d.update(created_by='user_account',updated_by='user_account')
 return d
def lit(s):return "'"+str(s).replace("'","''")+"'"
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def connect():
 c=duckdb.connect(':memory:')
 c.execute("set threads=4; set memory_limit='2600MB'; set TimeZone='UTC'; set preserve_insertion_order=true;")
 return c
def register(c,folder,t):
 c.execute(f'create or replace view "{t}" as select * from read_parquet({lit(folder/(t+".parquet"))})')
