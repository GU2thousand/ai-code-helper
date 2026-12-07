import json
import sys

sku, raw = sys.argv[1:]
if not raw.isascii() or not raw.isdecimal():
    print('stock: invalid count', file=sys.stderr)
    raise SystemExit(2)
print(json.dumps({'sku': sku, 'units': int(raw)}, separators=(',', ':')))
