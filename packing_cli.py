import argparse
from packing import batch_size

parser = argparse.ArgumentParser()
parser.add_argument('--count', type=int)
args = parser.parse_args()
print(batch_size(args.count))
