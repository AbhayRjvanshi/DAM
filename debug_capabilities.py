import sys
sys.path.insert(0, 'dam_backend')

from capabilities_api import get_user_capabilities

caps = get_user_capabilities(2, 'user')
print("User capabilities:")
for cap in caps['capabilities']:
    if cap['table_name'] == 'products':
        print(f"  {cap['action_type']} products: attemptable={cap['attemptable']}, note='{cap['note']}'")