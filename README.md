# Batch size fixture

`python3 -B packing_cli.py` uses the default of 4. Giving `--count 0` must
opt out and print 0, while a positive count is preserved.
